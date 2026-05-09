import requests
from bs4 import BeautifulSoup
from pypinyin import pinyin, Style

# 请求目标页面
url = "https://www.cae.cn/cae/html/main/col48/column_48_1.html"
response = requests.get(url)
response.encoding = 'utf-8'

# 解析HTML内容
soup = BeautifulSoup(response.text, 'html.parser')

# 定位每个院士条目
name_items = soup.find_all("li", class_="name_list")

# 存储结果的列表
name_pinyin_url_list = []

# 提取院士的名字、拼音和URL
base_url = "https://www.cae.cn"  # 网站的基本URL，用于补全链接
for item in name_items:
    # 获取中文名
    name = item.find("a").get_text(strip=True)
    # 转拼音
    name_pinyin = " ".join([word[0] for word in pinyin(name, style=Style.NORMAL)])
    # 获取完整URL
    href = item.find("a")["href"]
    full_url = base_url + href
    # 保存结果
    name_pinyin_url_list.append({
        "name": name,
        "pinyin": name_pinyin,
        "url": full_url
    })

OUTPUT_FILE = "data/中国工程院院士.md"
with open(OUTPUT_FILE, 'w') as f:
    f.write("| Name | Pinyin |\n")
    f.write("| ---- | ------ |\n")
    for entry in name_pinyin_url_list:
        f.write(f"| [{entry['name']}]({entry['url']}) | {entry['pinyin']} |\n")