# -*- coding: utf-8 -*-
# @Time     : 2025/10/5 00:34
# @Author   : Yao Jiamin
# @File     : text_split.py
# @Software : PyCharm
import re
import os
import json
from pathlib import Path
from tqdm import tqdm


def split_text(text, max_len=1500):
    """
    按照章节+句子边界切分文本，避免截断数字和小数点。
    """
    # 标题提示符（年报常见格式）
    section_pattern = r"(?:\n|^)([一二三四五六七八九十]{1,3}[、\.])"

    # 先在标题处分割
    parts = re.split(section_pattern, text)

    # 重组，保证标题和内容在一起
    chunks = []
    buffer = ""
    for i in range(len(parts)):
        if re.match(r"[一二三四五六七八九十]{1,3}[、\.]", parts[i]):
            if buffer:
                chunks.append(buffer.strip())
                buffer = ""
            buffer = parts[i]  # 加标题
        else:
            buffer += parts[i]
    if buffer:
        chunks.append(buffer.strip())

    # 再按长度切分
    final_chunks = []
    for chunk in chunks:
        while len(chunk) > max_len:
            # 找到 max_len 左右最近的句号/分号/换行符
            cut_pos = max(
                chunk.rfind("。", 0, max_len),
                chunk.rfind("；", 0, max_len),
                chunk.rfind("\n", 0, max_len)
            )
            if cut_pos == -1 or cut_pos < max_len * 0.6:
                # 如果没找到合适位置，硬切
                cut_pos = max_len
            final_chunks.append(chunk[:cut_pos + 1].strip())
            chunk = chunk[cut_pos + 1:]
        if chunk.strip():
            final_chunks.append(chunk.strip())

    return final_chunks[1:]


if __name__ == "__main__":
    years = ['2020']
    for year in years:
        print(f'开始处理{year}文本')
        txt_folder_path = fr'D:\Data\MD&A\txt\{year}\\'
        json_folder_path = fr'D:\Data\MD&A\json\{year}\\'
        os.makedirs(os.path.dirname(json_folder_path), exist_ok=True)

        files = list(Path(txt_folder_path).glob('*.txt'))
        for file in tqdm(files):
            try:
                with open(file, "r", encoding="utf-8") as f:
                    text = f.read()
                # 切分
                result = split_text(text, max_len=1500)
                # 输出 JSON 文件（同名）
                with open(json_folder_path + file.stem + "_chunks.json", "w", encoding="utf-8") as f:
                    json.dump(result, f, ensure_ascii=False, indent=2)

            except Exception as e:
                print(f"处理PDF时出错: {e}")


