'''
Description: Search Google Scholar for articles containing 
    the keywords and store the results in a CSV file
Author: Chen Xiaofu
Date: 2024-04-17 21:58:30
LastEditTime: 2024-04-18 11:11:43
LastEditors: Chen XiaoFu
Contact me: 2020302191130@whu.edu.cn
'''
from scholarly import scholarly
from pandas import DataFrame

SINCE_YEAR = 2019
# Source query to limit search to top security conferences
SOURCE_QUERY = 'source:"Symposium on Security and Privacy" OR \
 source:"Computer and Communications Security" OR \
 source:"Network and Distributed System Security" OR \
 source:NDSS OR \
 source:"Usenix Security Symposium"'
START_IDX = 1

qs_china_top_40_universities = [
    "Tsinghua University",
    "Peking University",
    "Fudan University",
    "University of Science and Technology of China",
    "Shanghai Jiao Tong University",
    "Zhejiang University",
    "Nanjing University",
    "Sun Yat-sen University",
    "Wuhan University",
    "Harbin Institute of Technology",
    "Beijing Normal University",
    "Huazhong University of Science and Technology",
    "Tongji University",
    "Xi'an Jiaotong University",
    "Beihang University",
    "Shandong University",
    "Southeast University",
    "Nankai University",
    "Tianjin University",
    "Jilin University",
    "Sichuan University",
    "University of Electronic Science and Technology of China",
    "Xiamen University",
    "Dalian University of Technology",
    "Beijing Institute of Technology",
    "East China Normal University",
    "Renmin University of China",
    "South China University of Technology",
    "Central South University",
    "Chongqing University",
    "Lanzhou University",
    "Shenzhen University",
    "Nanjing University of Science and Technology",
    "Beijing University of Chemical Technology",
    "Beijing University of Posts and Telecommunications",
    "China Agricultural University",
    "China University of Geosciences (Beijing)",
    "China University of Petroleum (Beijing)",
    "Northeastern University (China)",
    "Northwest A&F University"
    # ... 其他学校的英文名称
]

import openpyxl

def read_first_column(file_path):
    # 打开xlsx文件
    workbook = openpyxl.load_workbook(file_path)
    # 选择活动的工作表
    sheet = workbook.active
    # 从第二行开始读取第一列的数据
    column_data = [sheet.cell(row=i, column=1).value for i in range(2, sheet.max_row + 1)]
    return column_data

# 获取学者的信息
def get_author_info(author_id):
    # 使用scholarly的search_author_id方法获取学者的数据
    author_data = scholarly.search_author_id(author_id)
    # 提取所需信息
    scholarly.fill(author_data)
    # print(author_data)
    # exit(0)
    homepage = author_data.get('homepage', '')
    email = author_data.get('email', '')
    hindex = author_data.get('hindex', '')
    g_home = f'https://scholar.google.com/citations?user={author_id}'
    return {'home':homepage,
            'ghome':g_home,
            'email':email,
            'hindex':hindex} 

# def get_h_index(author_id):
#     # 搜索学者的公开信息
#     author = scholarly.search_author_id(author_id)
#     # 填充学者的详细信息
#     scholarly.fill(author)
#     # 返回 h 指数
#     return author['hindex']

def search_scholar(keywords):
    title_name_lis = read_first_column('domestic_entries.xlsx')
    # from scholarly import ProxyGenerator
    
    # pg = ProxyGenerator()
    # success = pg.SingleProxy("127.0.0.1:7890")
    
    # #第二个参数ProxyGenerator()代表强制使用代理
    # scholarly.use_proxy(pg,ProxyGenerator())
    # Use Scholarly to search for articles containing the keywords
    search_query = scholarly.search_pubs(f'{keywords} {SOURCE_QUERY}', patents=False, 
                                         citations=False, year_low=SINCE_YEAR, 
                                         start_index=START_IDX)
    
    # storage the results, include the journal, pub_year, title, authors, and author_id
    # create pandas DataFrame instead of list to store the results
    res_pd = DataFrame(columns=['journal', 'pub_year', 'authors', 'title', 'author_id', 'pdf_url'])
    author_lis=[]
    # Iterate through the returned generator object to get articles
    for article in search_query:
        # Fetch more detailed information
        # scholarly.fill(article)
        
        # Get the article details
        journal = article['bib'].get('journal', '')
        pub_year = article['bib'].get('pub_year', '')
        title = article['bib'].get('title', '')
        authors = article['bib'].get('author', [])
        author_id = article['author_id']
        pdf_url = article['bib'].get('eprint_url', '')
        # store into the DataFrame
        # append is deprecated


        res_pd = res_pd.append({'journal':journal, 'pub_year':pub_year, 
                                'title':title, 'authors':authors, 
                                'author_id':author_id, 'pdf_url':pdf_url}, 
                                ignore_index=True)
        # store into csv file
        res_pd.to_csv('results.csv', index=False)
        

# Replace 'your keywords here' with your actual search keywords
search_scholar('network secure strategies')