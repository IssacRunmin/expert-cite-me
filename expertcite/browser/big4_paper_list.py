import requests
from bs4 import BeautifulSoup
import pandas as pd
from tqdm import tqdm

def extract_info_sp(url, out_file):
    response = requests.get(url)
    soup = BeautifulSoup(response.text, 'html.parser')

    papers = soup.find_all('div', class_='list-group-item')

    data = []
    fail_ct = 0
    for paper in papers:
        try:
            title = paper.find('b').text
            title = title.strip()
            parts = paper.text.split('\n')
            lens = [len(p) if '(' in p else 0 for p in parts]
            max_idx = max(range(len(lens)), key=lens.__getitem__)
            authors = parts[max_idx].split(', ')
            first_author, affiliation = authors[0].split(' (', 1)
            first_author = first_author.strip()
            affiliation = affiliation.rstrip(')')
            affiliation = affiliation.strip()
            other_authors = ', '.join(authors[1:])
            data.append([title, first_author, affiliation, other_authors])
        except:
            fail_ct += 1
            print(f'#{fail_ct}: {paper.text.strip()}')

    df = pd.DataFrame(data, columns=['标题', '第一作者', '单位', '其他作者单位'])
    df.to_excel(f'data/{out_file}.xlsx', index=False)

PARAMS_SP = [
    # ['https://www.ieee-security.org/TC/SP2019/program-papers.html', 'sp2019'],
    # ['https://www.ieee-security.org/TC/SP2020/program-papers.html', 'sp2020'],
    # ['https://www.ieee-security.org/TC/SP2021/program-papers.html', 'sp2021'],
    # ['https://www.ieee-security.org/TC/SP2022/program-papers.html', 'sp2022'],
    # ['https://sp2023.ieee-security.org/program-papers.html', 'sp2023'],
]

for param in PARAMS_SP:
    extract_info_sp(param[0], param[1])

def extract_info_usenix(url, out_file):
    response = requests.get(url)
    soup = BeautifulSoup(response.text, 'html.parser')

    papers = soup.find_all('article', class_='node node-paper view-mode-schedule')

    data = []
    fail_ct = 0
    for paper in papers:
        try:
            title = paper.find('h2', class_='node-title').text
            title = title.strip()
            authors = paper.find('div', class_='field-items').text.split('; ')
            other_authors = []
            if len(authors) > 1:
                parts = authors[0].split(', ')
                if len(parts) == 2:
                    first_author, affiliation = parts[0], parts[1]
                elif len(parts) >= 3:
                    first_author, affiliation = parts[0], parts[-1]
                    other_auth_tmp = ', '.join(parts[1:-1])
                    other_authors.append(f'{other_auth_tmp} ({parts[-1]})')
                else:  # special case: match 1
                    print(f'special: {authors}')
                    first_author = parts[0]
                    affiliation = authors[1]
                for auth in authors[1:]:
                    if ',' in auth:
                        author, aff = auth.split(', ', 1)
                        other_authors.append(f'{author} ({aff})')
            else:
                author_parts = authors[0].split(', ')
                first_author, affiliation = author_parts[0], author_parts[-1]
                for auth in authors[1:-1]:
                    other_authors.append(f'{auth} ({affiliation})')
            other_author_str = ', '.join(other_authors)
            data.append([title, first_author, affiliation, other_author_str])
        except:
            fail_ct += 1
            print(f'#{fail_ct}: {paper.text.strip()}')

    df = pd.DataFrame(data, columns=['标题', '第一作者', '单位', '其他作者单位'])
    # df.to_csv(f'papers.csv', index=False, encoding='utf-8')
    df.to_excel(f'data/{out_file}.xlsx', index=False)

PARAMS_USENIX = [
    # ['https://www.usenix.org/conference/usenixsecurity20/spring-accepted-papers', 'security20q1'],
    # ['https://www.usenix.org/conference/usenixsecurity20/summer-accepted-papers', 'security20q2'],
    # ['https://www.usenix.org/conference/usenixsecurity20/fall-accepted-papers', 'security20q3'],
    ['https://www.usenix.org/conference/usenixsecurity19/technical-sessions', 'security19'],
    ['https://www.usenix.org/conference/usenixsecurity20/technical-sessions', 'security20'],
    ['https://www.usenix.org/conference/usenixsecurity21/technical-sessions', 'security21'],
    ['https://www.usenix.org/conference/usenixsecurity22/technical-sessions', 'security22'],
    ['https://www.usenix.org/conference/usenixsecurity23/technical-sessions', 'security23'],
]

for param in PARAMS_USENIX:
    extract_info_usenix(param[0], param[1])


def extract_info_ndss(url, out_file):
    response = requests.get(url)
    soup = BeautifulSoup(response.text, 'html.parser')

    links = soup.find_all('a', class_='paper-link-abs')
    data = []
    fail_ct = 0
    for link in tqdm(links):
        try: 
            paper_url = link['href']
            paper_response = requests.get(paper_url)
            paper_soup = BeautifulSoup(paper_response.text, 'html.parser')
            title = paper_soup.find('h1', class_='entry-title').text
            author_str = paper_soup.find('div', class_='paper-data').text.split('\n\n')[0]
            authors = author_str.split('),')
            first_author, affiliation = authors[0].split(' (', 1)
            first_author = first_author.strip()
            affiliation = affiliation.rstrip(')')
            other_author_str = author_str.split('),', 1)[-1]
            data.append([title, first_author, affiliation, other_author_str])
        except:
            fail_ct += 1
            print(f'#{fail_ct}: {paper_response.text.strip()}')

    df = pd.DataFrame(data, columns=['标题', '第一作者', '单位', '其他作者单位'])
    # df.to_csv(f'papers.csv', index=False, encoding='utf-8')
    df.to_excel(f'data/{out_file}.xlsx', index=False)

PARAMS_NDSS = [
    # ['https://www.ndss-symposium.org/ndss2023/accepted-papers/', 'ndss2023'],
    # ['https://www.ndss-symposium.org/ndss2022/accepted-papers/', 'ndss2022'],
    # ['https://www.ndss-symposium.org/ndss2021/accepted-papers/', 'ndss2021'],
    # ['https://www.ndss-symposium.org/ndss2020/accepted-papers/', 'ndss2020'],
    # ['https://www.ndss-symposium.org/ndss2019/accepted-papers/', 'ndss2019']
]

for param in PARAMS_NDSS:
    extract_info_ndss(param[0], param[1])


def extract_info_ccs_1(url, out_file):
    response = requests.get(url)
    soup = BeautifulSoup(response.text, 'html.parser')

    rows = soup.find_all('tr')
    data = []
    fail_ct = 0
    for row in rows:
        try:
            
            title = row.find('strong').text
            title = title.replace('\n ','')
            last_word = title.split()[-1]
            author_str = row.text.split(f'{last_word}\n')[1]
            if ';' in author_str:
                authors = author_str.split(';')
            else:
                authors = author_str.split('),')
            first_author, affiliation = authors[0].split(' (', 1)
            first_author = first_author.replace('\n ', '')
            first_author = first_author.strip()
            affiliation = affiliation.rstrip(')')
            affiliation = affiliation.replace('\n ', '')
            other_authors = ','.join(authors[1:-1])
            other_authors = other_authors.replace('\n ', '')
            data.append([title, first_author, affiliation, other_authors])
        except:
            fail_ct += 1
            print(f'#{fail_ct}: {row.text.strip()}')
    df = pd.DataFrame(data, columns=['标题', '第一作者', '单位', '其他作者单位'])
    # df.to_csv(f'papers.csv', index=False, encoding='utf-8')
    df.to_excel(f'data/{out_file}.xlsx', index=False)

PARAMS_CCS_1 = [
    # ['https://sigsac.org/ccs/CCS2019/index.php/program/accepted-papers/', 'ccs2019'],
]

for param in PARAMS_CCS_1:
    extract_info_ccs_1(param[0], param[1])

def extract_info_ccs_2(url, out_file):
    response = requests.get(url)
    soup = BeautifulSoup(response.text, 'html.parser')

    papers = soup.find_all('div', class_='row papers-item')
    data = []
    fail_ct = 0
    for paper in papers:
        try:
            title = paper.find('b').text
            authors = paper.find('p').text.split(';')
            first_author, affiliation = authors[0].split(' (', 1)
            affiliation = affiliation.rstrip(')')
            other_authors = ', '.join(authors[1:])
            other_authors = other_authors.replace(';\n                 ', ',')
            other_authors = other_authors.replace('\n                  ', '')
            other_authors = other_authors.replace('\n', '')
            data.append([title, first_author, affiliation, other_authors])
        except:
            fail_ct += 1
            print(f'#{fail_ct}: {paper.text.strip()}')
    df = pd.DataFrame(data, columns=['标题', '第一作者', '单位', '其他作者单位'])
    # df.to_csv(f'papers.csv', index=False, encoding='utf-8')
    df.to_excel(f'data/{out_file}.xlsx', index=False)

PARAMS_CCS_2 = [
    # ['https://www.sigsac.org/ccs/CCS2020/accepted-papers.html', 'ccs2020'],
    # ['https://www.sigsac.org/ccs/CCS2021/accepted-papers.html', 'ccs2021'],
]

for param in PARAMS_CCS_2:
    extract_info_ccs_2(param[0], param[1])

def extract_info_ccs_3(url, out_file):
    response = requests.get(url)
    soup = BeautifulSoup(response.text, 'html.parser')

    rows = soup.find_all('tr')
    data = []
    fail_ct = 0
    for row in rows:
        try:
            title = row.find('td').text
            title = title.replace('\n ','')
            last_word = title.split()[-1]
            author_str = row.text.split(f'{last_word}\n')[1]
            if ';' in author_str:
                authors = author_str.split(';')
            else:
                authors = author_str.split('),')
            first_author, affiliation = authors[0].split(' (', 1)
            first_author = first_author.replace('\n ', '')
            first_author = first_author.strip()
            affiliation = affiliation.rstrip(')')
            affiliation = affiliation.replace('\n ', '')
            other_authors = ','.join(authors[1:-1])
            other_authors = other_authors.replace('\n ', '')
            data.append([title, first_author, affiliation, other_authors])
        except:
            fail_ct += 1
            print(f'#{fail_ct}: {row.text.strip()}')
    df = pd.DataFrame(data, columns=['标题', '第一作者', '单位', '其他作者单位'])
    # df.to_csv(f'papers.csv', index=False, encoding='utf-8')
    df.to_excel(f'data/{out_file}.xlsx', index=False)

PARAMS_CCS_3 = [
    # ['https://www.sigsac.org/ccs/CCS2022/program/accepted-papers.html', 'ccs2022'],
]

for param in PARAMS_CCS_3:
    extract_info_ccs_3(param[0], param[1])

def extract_info_ccs_4(filename, out_file):
    with open(filename, 'r') as f:
        text = f.readlines()
    
    data = []
    fail_ct = 0
    title = ''
    first_author = ''
    affiliation = ''
    other_authors = []
    for line in text:
        if '(' not in line:
            other_authors_str = ', '.join(other_authors)
            if first_author:
                data.append([title, first_author, affiliation, other_authors_str])
            title = line
            first_author = ''
            affiliation = ''
            other_authors = []
        else:
            if not first_author:
                first_author, affiliation = line.split('(', 1)
                first_author = first_author.strip()
                affiliation = affiliation.rstrip(')')
    df = pd.DataFrame(data, columns=['标题', '第一作者', '单位', '其他作者单位'])
    # df.to_csv(f'papers.csv', index=False, encoding='utf-8')
    df.to_excel(f'data/{out_file}.xlsx', index=False)

# extract_info_ccs_4('ccs2023.md', 'ccs2023')