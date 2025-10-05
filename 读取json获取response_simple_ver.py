# -*- coding: utf-8 -*-
# @Time     : 2025/9/29 14:36
# @Author   : Yao Jiamin
# @File     : 读取json获取response.py
# @Software : PyCharm
import json
import requests
import re
import os
import pandas as pd
from tqdm import tqdm
from pathlib import Path
from statistics import mean

# ========== 1. 配置部分 ==========
API_KEY = "#"  # 如果用本地模型，可以换接口
REQUEST_TIMEOUT = 60

# 示例：你预定义的 KPI 词典
KPI_LIST = ["ROE", "毛利率", "营业收入", "现金流", "存货周转率", "研发投入"]

# ========== 2. Prompt 设计 ==========
def extract_json_from_response(response):
    # 1. 提取 content
    content = response['choices'][0]['message']['content']
    # 2. 去掉 markdown 代码块
    match = re.search(r'```json\s*(\{.*\})\s*```', content, re.DOTALL)
    if match:
        json_str = match.group(1)
    else:
        # 兼容没有包裹的情况
        json_str = content.strip()
    if not json_str:
        print("⚠️ LLM返回内容为空：", content)
        return None
    try:
        return json.loads(json_str)
    except Exception as e:
        print("⚠️ JSON解析失败：", e)
        print("原始内容：", json_str)
        return None

def build_prompt(chunk_text):
    """
    为每个 MD&A 段落生成 prompt
    """
    prompt = f"""
        你将阅读上市公司年报的管理层讨论与分析（MD&A）中的一段话。
        根据其中的叙述文字部分，请回答以下问题：
        
        1. 该段是否披露了财务或经营相关的具体指标？（是/否）
        2. 是否存在“模糊、积极但缺乏数据”的表述？请列出。
        3. 是否存在“回避负面信息”的迹象？（例如只强调正面但未提及负面）
        
        请用 JSON 格式输出，字段如下：
        {{
          "has_kpi": true/false,
          "vague_positive": [...],
          "avoiding_negative": true/false
        }}
        段落内容如下：
        {chunk_text}
        """
    return prompt

def call_llm(prompt: str, max_tokens: int = 512) -> str:
    url = "https://open.bigmodel.cn/api/paas/v4/chat/completions"

    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }

    data = {
        "model": "glm-4-flash",
        "messages": [
            {"role": "user", "content": prompt}
        ],
        "temperature": 0.0,
        "top_p": 1.0
    }

    response = requests.post(url, headers=headers, json=data, timeout=REQUEST_TIMEOUT)

    if response.status_code == 200:
        return extract_json_from_response(response.json())
    else:
        return None

# ========== 4. 聚合结果 ==========
def aggregate_results(results):
    """
    根据所有段落结果，计算选择性披露指数
    """
    kpi_coverage = sum(1 for r in results if r and r["has_kpi"]) / len(results)
    vague_ratio = mean([len(r["vague_positive"]) for r in results if r]) if results else 0
    avoiding_ratio = sum(1 for r in results if r and r["avoiding_negative"]) / len(results)

    # 选择性披露指数（简单加权示例，可自行调整权重）
    selective_index = 0.4 * (1 - kpi_coverage) + 0.3 * vague_ratio + 0.3 * avoiding_ratio

    return {
        "kpi_coverage": kpi_coverage,
        "vague_ratio": vague_ratio,
        "avoiding_ratio": avoiding_ratio,
        "selective_disclosure_index": selective_index
    }


# ========== 5. 主流程 ==========
def process_json(json_file, output_file="results.json"):
    with open(json_file, "r", encoding="utf-8") as f:
        chunks = json.load(f)

    results = []
    for chunk in chunks:
        prompt = build_prompt(chunk["text"])
        result = call_llm(prompt)
        if result:
            # 附加段落信息
            print(result)
            results.append(result)
            result.update({
                "section_id": chunk["section_id"],
            })
            results.append(result)

    # 聚合结果
    summary = aggregate_results(results)
    df.loc[df["code"] == chunks[0]["company_id"], summary.keys()] = summary.values()


if __name__ == "__main__":
    # 示例：处理切分好的文件
    years = [2024]
    count = 2
    # 如果需要批量处理
    for year in years:
        print(f'开始处理{year}文本')
        json_folder_path = fr'D:\Data\MD&A\json\{year}\\'
        ouput_folder_path = fr'D:\Data\MD&A\statistic_outcome\\'
        os.makedirs(os.path.dirname(ouput_folder_path), exist_ok=True)

        df = pd.read_csv(r"Data/7年上市公司.xlsx", dtype=str)

        files = list(Path(json_folder_path).glob('*.json'))
        for file in tqdm(files):
            try:
                process_json(file)
            except Exception as e:
                print(f"处理{file.stem}时出错: {e}")

        df.to_csv(f"{ouput_folder_path}{year}summary.csv", index=False)


