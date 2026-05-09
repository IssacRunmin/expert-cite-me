# -*- coding: utf-8 -*-
"""xmol_teacher_crawl.py

This script is used to crawl the information of teachers from the x-mol website.
Using Beautiful Soup with Proxy Pool
TODO:
 - [ ] Use parallel processing to speed up the crawling process
"""

__author__ = "Runmin Ou"

import os
import json
import re
import requests
import concurrent.futures

from bs4 import BeautifulSoup
import pandas as pd

from state import load_state

REPROCESS = False
COLUMNS = ("是否问过", "具体", "人名", "单位", "职称/Title", 
           "优青/杰青/重点项目负责人", "年龄", "几处", "代码", 
           "研究方向", "2023年问的人")
URL = "https://www.x-mol.com/university"
SEARCH_URL = "/searchTutor/complex?name={name}&university={university}&research=&area="
RE_SPLIT_COMPANYS = [re.compile(r"(.*大学).*学院"), 
                     re.compile(r"(.*科学院).*所"),
                     re.compile(r"(.*科学院).*研究院"),
                     re.compile(r"(.*大学)（.*"),]
RE_AGE_BORN = re.compile(r"(19\d{2})年(\d{1,2}月)?生")
RE_AGE_EDUCATE = re.compile(r"(\d{4})([\.年]\d{1,2})?-(\d{4})([\.年]\d{1,2})?(.*?)\s?(学士|硕士|博士)")

MATCH_RATE = 0.8 # 90% match rate of university
NOT_HOLD = ["参加", "参与"]

def get_proxy():
    return requests.get("http://127.0.0.1:5010/get/?type=http").json()


def delete_proxy(proxy):
    requests.get("http://127.0.0.1:5010/delete/?proxy={}".format(proxy))


def get_html(url:str):
    # ...
    retry_count = 10
    proxy = get_proxy().get("proxy")
    if proxy is None:
        print("No Proxy")
        return None
    while retry_count > 0:
        try:
            proxies = {"http": "http://{}".format(proxy), "https": "https://{}".format(proxy)}
            html = requests.get(url, proxies=proxies)
            if "为了保护X-MOL系统安全" in html.text:
                print("Blocked")
                delete_proxy(proxy)
                retry_count -= 1
                proxy = get_proxy().get("proxy")
                if proxy is None:
                    print("No Proxy")
                    return None
                continue
            # 使用代理访问
            return html
        except Exception as e:
            retry_count -= 1
            # 删除代理池中代理
            delete_proxy(proxy)
    return None


def query_search(in_row) -> int:
    row = in_row._asdict()
    # transfer the one that no complate with nametuple
    row[COLUMNS[4]] = row['_4']
    row[COLUMNS[5]] = row['_5']
    row[COLUMNS[10]] = row['_10']
    del row['_4'], row['_5'], row['_10']
    # split the company
    company_query = row["单位"]
    for re_company in RE_SPLIT_COMPANYS:
        match = re_company.match(company_query)
        if match:
            company_query = match.group(1)
            break
    # update the company
    row["单位"] = company_query
    query_url = URL + SEARCH_URL.format(name=row["人名"], university=company_query)
    print(f"Query: {query_url}")
    response = get_html(query_url)
    if response is None:
        # print(f"No Response: {row['人名']} with {company_query}")
        return (row, 2)
    # parse the response
    soup = BeautifulSoup(response.text, "html.parser")
    # get the teacher info
    teacher_info = soup.find("div", class_="teacher-search-list")
    if teacher_info is None:
        # print(f"Failed: {row['人名']} with {company_query}")
        return (row, 2)
    # get the a tags in the teacher info
    a_tags = teacher_info.find_all("a")
    found = False
    for a_tag in a_tags:
        # get the info from span
        info_spans = a_tag.find_all("span")
        name = info_spans[0].text.strip()
        if name != row["人名"]:
            continue
        company_span = info_spans[4]
        # extract match
        found = company_query in company_span.text.strip()
        if not found:
            # calculate the match rate
            font_elems = company_span.find_all("font")
            if len(font_elems) == 0:
                found = False
            else:
                match_len = sum([len(font_elem.text.strip()) for font_elem in font_elems])
                found = match_len / len(company_query) > MATCH_RATE
        if not found:
            # print(f"Failed: {row['人名']} with {company_query}")
            continue
        # print(f"Success: {row['人名']} with {company_query}")
        department = info_spans[5].text.strip()
        title = info_spans[1].text.strip()
        interest_p = a_tag.find("p")
        research_interests = interest_p.text.strip()
        research_interests = research_interests.replace("研究领域：", "").strip()[:100]
        url = URL + a_tag.get("href")
        # update the row
        row["单位"] = company_span.text.strip()
        row["职称/Title"] = title + '，' + department
        row["研究方向"] = research_interests + '｜' + \
            row["研究方向"] if not pd.isna(row["研究方向"]) else ""
        row["具体"] = url
        break
    return (row, 1 if found else 0)


def main(in_csv:str, out_csv:str, state_file:str) -> dict:
    state, res_df = load_state(out_csv, state_file, COLUMNS)
    in_pd = pd.read_csv(in_csv)
    # remain the index max_workers=1
    with concurrent.futures.ThreadPoolExecutor() as executor:
        futures = {executor.submit(query_search, row): row for row in in_pd.itertuples(index=False)}
        for future in concurrent.futures.as_completed(futures):
        # results = executor.map(query_search, in_pd.itertuples(index=False))
        # process the future results, store the in_pd into out_csv
        # for index, res in enumerate(results):
            try:
                res = future.result()
            except Exception as e:
                print(f"Error: {e}")
                continue
            row, found = res
            if found == 1:
                print(f"Found: {row['人名']} - {row['单位']} - {row['职称/Title']}")
                res_df = res_df.append(row, ignore_index=True)
            elif found == 0:
                print(f"Failed: {row['人名']} - {row['单位']}")
                state["failed"].append(row["人名"])
            else:
                print(f"No Response: {row['人名']} - {row['单位']}")
                continue
            state["completed"].append(row["人名"])
            # save the state to state_file
            with open(state_file, "w", encoding="utf-8") as f:
                json.dump(state, f, ensure_ascii=False, indent=4)
            # save the res_df
            res_df.to_csv(out_csv, encoding="utf-8", index=False)
    return state


if __name__ == "__main__":
    state = main("data/important_2023_code.csv", "data/important_2023_all.csv", "data/states/important_2023_all.json")
    # print(state)