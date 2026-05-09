import requests
from pypinyin import pinyin, Style

import pandas as pd
from bs4 import BeautifulSoup

def convert_to_english_name(chinese_name, style="normal"):
    """
    将中文名字转换成英文名（拼音）。
    
    参数:
    - chinese_name: 中文名字字符串（如 "张伟"）
    - style: 拼音样式，"normal" 为普通拼音（默认），"capitalized" 将首字母大写。
    
    返回:
    - 转换后的英文名字符串
    """
    # 使用普通拼音模式
    if style == "normal":
        pinyin_list = pinyin(chinese_name, style=Style.NORMAL)
    elif style == "capitalized":
        pinyin_list = pinyin(chinese_name, style=Style.NORMAL)
        # 首字母大写
        pinyin_list = [[word.capitalize()] for word_list in pinyin_list for word in word_list]
    else:
        raise ValueError("Invalid style. Use 'normal' or 'capitalized'.")
    
    # 将拼音列表合并为一个字符串
    english_name = " ".join([item[0] for item in pinyin_list])
    return english_name

# 获取网页源代码
url = "https://zh.wikipedia.org/wiki/%E4%B8%AD%E5%9B%BD%E7%A7%91%E5%AD%A6%E9%99%A2%E9%99%A2%E5%A3%AB%E5%88%97%E8%A1%A8"
response = requests.get(url)
response.encoding = 'utf-8'

# 解析网页
soup = BeautifulSoup(response.text, 'html.parser')

# 找到所有表格
tables = soup.find_all('table')

# 遍历表格提取第一列的人名
all_names = []

ended = False

for table in tables[:-2]:
    rows = table.find_all('tr')  # 获取表格的所有行
    for row in rows:
        cells = row.find_all('td')  # 获取行中的所有单元格
        if cells:  # 确保不是表头行
            if len(cells) < 6:
                continue
            first_column = cells[0]  # 第一列
            department = cells[1]
            year_in = cells[2]
            direction = cells[4]
            afflication = cells[5]
            name = first_column.get_text(strip=True)  # 提取文本并去除多余的空格
            department_str = department.get_text(strip=True)
            year_str = year_in.get_text(strip=True)
            direction_str = direction.get_text(strip=True)

            url_part = first_column.find('a')
            url = url_part["href"] if url_part else ""  # 提取链接
            if url:
                url = "https://zh.wikipedia.org" + url
            afflication_str = afflication.get_text(strip=True)
            if len(name) <= 3:
                pinyin_t = convert_to_english_name(name, "capitalized")
            elif "（" in name:
                name_parts = name.split("（")
                name = name_parts[0]
                pinyin_t = name_parts[1][:-1].replace("英语：", "")
            else:
                pinyin_t = ""
            if "首页" in name: 
                ended = True
                break
            if "页首" in name:
                continue
            all_names.append((name, pinyin_t, url, afflication_str, department_str, year_str, direction_str))
    if ended:
        break

OUTPUT_FILE = "data/中科院院士.md"
with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
    f.write("# 中国科学院院士列表\n\n")
    f.write("以下是中国科学院院士列表，包括院士的中文名、拼音、所属单位等信息。\n\n")
    f.write("## 院士列表\n\n")
    f.write("| Name | Pinyin | Afflication | Department | YearIn | Direction |\n")
    f.write("| ---- | ------ | ----------- | ---------- | ------ | --------- |\n")
    for name, pinyin_t, url, afflication_str, department_str, year_str, direction_str in all_names:
        f.write(f"| [{name}]({url}) | {pinyin_t} | {afflication_str} | {department_str} | {year_str} | {direction_str} |\n")