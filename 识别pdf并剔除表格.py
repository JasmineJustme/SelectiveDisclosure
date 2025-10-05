# -*- coding: utf-8 -*-
# @Time     : 2025/10/3 14:03
# @Author   : Yao Jiamin
# @File     : 识别pdf并剔除表格.py
# @Software : PyCharm
import pdfplumber
import os
from pathlib import Path
from tqdm import tqdm
import re

HEADING = "管理层讨论与分析"
END_TITLES = ["公司治理", "环境和社会责任", "重要事项", "股份变动及股东情况"]


def extract_text_excluding_tables(pdf_path):
    """
    提取PDF中除表格之外的文字
    """
    collecting = False
    collected_text = []

    with pdfplumber.open(pdf_path) as pdf:
        pages = pdf.pages[5:]
        for page_num, page in enumerate(pages):
            # 提取表格
            table_bboxes = []
            table_obj = page.find_tables()
            if table_obj:
                for tbl in table_obj:
                    table_bboxes.append(tbl.bbox)

            non_table_text = extract_text_from_non_table_areas(page, table_bboxes)
            if not non_table_text:
                continue

            # 查找章节标题和结束标志
            if not collecting:
                heading_idx = non_table_text.find(HEADING)
                if heading_idx != -1:
                    collecting = True
                    non_table_text = non_table_text[heading_idx:]  # 从标题开始收集

            if collecting:
                # 检查是否遇到结束标志
                end_idx = -1
                for end_title in END_TITLES:
                    idx = non_table_text.find(end_title)
                    if idx != -1:
                        end_idx = idx
                        break
                if end_idx != -1:
                    text_part = non_table_text[:end_idx]
                    # 删除包含“适用不适用”的行
                    filtered_lines = [line for line in text_part.splitlines() if not re.search(r"适用.{0,3}不适用", line)]
                    collected_text.append('\n'.join(filtered_lines))
                    break
                else:
                    filtered_lines = [line for line in non_table_text.splitlines() if not re.search(r"适用.{0,3}不适用", line)]
                    collected_text.append('\n'.join(filtered_lines))

    return "\n".join(collected_text)


def extract_text_from_non_table_areas(page, table_bboxes):
    """
    从非表格区域提取文字
    """
    # 获取页面中的所有字符
    chars = page.chars

    # 过滤掉在表格区域内的字符
    non_table_chars = []
    for char in chars:
        char_bbox = (char['x0'], char['top'], char['x1'], char['bottom'])
        if not is_in_any_table(char_bbox, table_bboxes):
            non_table_chars.append(char)

    # 将字符按行分组
    lines = {}
    for char in non_table_chars:
        line_key = round(char['top'])  # 使用top作为行的标识
        if line_key not in lines:
            lines[line_key] = []
        lines[line_key].append(char)

    # 按行排序并构建文本
    text_lines = []
    for line_key in sorted(lines.keys()):
        line_chars = sorted(lines[line_key], key=lambda x: x['x0'])
        line_text = ''.join(char['text'] for char in line_chars)
        text_lines.append(line_text)

    return '\n'.join(text_lines)


def is_in_any_table(char_bbox, table_bboxes, threshold=5):
    """
    判断字符是否在表格区域内
    threshold: 容错阈值，避免边界问题
    """
    char_x0, char_top, char_x1, char_bottom = char_bbox

    for table_bbox in table_bboxes:
        tbl_x0, tbl_top, tbl_x1, tbl_bottom = table_bbox

        # 检查字符是否与表格区域重叠（考虑阈值）
        if (char_x1 > tbl_x0 + threshold and
                char_x0 < tbl_x1 - threshold and
                char_bottom > tbl_top + threshold and
                char_top < tbl_bottom - threshold):
            return True

    return False


# 使用示例
if __name__ == "__main__":
    years = ['2020']
    for year in years:
        print(f'开始处理{year}文本')
        pdf_folder_path = fr'D:\Data\MD&A\PDF\{year}\\'
        ouput_folder_path = fr'D:\Data\MD&A\txt\{year}\\'
        os.makedirs(os.path.dirname(ouput_folder_path), exist_ok=True)

        files = list(Path(pdf_folder_path).glob('*.pdf'))
        # 测试用
        files = list(Path('D:\PycharmProjects\MD&A\Data').glob('*.pdf'))
        for pdf_file in tqdm(files):
            try:
                text_without_tables = extract_text_excluding_tables(pdf_file)
                with open(ouput_folder_path + pdf_file.stem+ ".txt", "w", encoding="utf-8") as f:
                    f.write(text_without_tables)

            except Exception as e:
                print(f"处理PDF时出错: {e}")
