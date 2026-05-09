'''
Description: Use scholarly to get paper pdf
    and given the paper information, find the corresponding reference.
Author: Runmin Ou
Date: 2025-02-19
'''
import os
import re
import time
import copy
import csv
import json
import logging
import requests
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Dict, List, Any, Union

from bs4 import BeautifulSoup
from scholarly import scholarly
from scholarly import ProxyGenerator

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By

PARENT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PDF_DIR = os.path.join(PARENT_DIR, "data", "papers")
INPUT_FILE = os.path.join(PARENT_DIR, "data",  "Results_WenyuanXu.jsonl")
USE_PROXY = False
SCHOLAR_PROXY = {
    "http": "http://127.0.0.1:7890",
    "https": "http://127.0.0.1:7890"
}

PDF_PROXY = {
    "http": "http://runmin:db2013@127.0.0.1:7082",
    "https": "http://runmin:db2013@127.0.0.1:7082"
}

# define the paper info dict
class PaperInfo:
    def __init__(self, id:int, title:str, year:int, scholars:dict, publication:str, 
                 citations:Union[List[int], Dict[int, List[List]]],
                 authors:str="", url:str="", pdf_url:str="", abstract:str="", author_ids:List[str]=None):
        self.ID = id
        self.Title = title
        self.Year = year
        self.Scholars = copy.deepcopy(scholars)
        self.Publication = publication
        if isinstance(citations, list):
            self.Citations:Dict[int, List[List]] = {}
            for citation in citations:
                self.Citations[citation] = []
        elif isinstance(citations, dict):
            self.Citations = copy.deepcopy(citations)
        self.Authors = authors
        if author_ids is None:
            self.AuthorIDs = []
        self.Abstract = abstract
        self.URL = url
        self.PDF = pdf_url
    
    def __init__(self, info:dict):
        self.ID = info['ID']
        self.Title = info['Title']
        self.Year = info['Year']
        self.Scholars = copy.deepcopy(info['Scholars'])
        self.Publication = info['Publication']
        self.Citations = copy.deepcopy(info['Citations'])
        self.Authors = info.get('Authors', "")
        self.AuthorIDs = info.get('AuthorIDs', [])
        self.Abstract = info.get('Abstract', "")
        self.URL = info.get('URL', "")
        self.PDF = info.get('PDF', "")

    @property
    def pdf_name(self):
        pdf_name = self.Title.replace(' ', '_') + '.pdf'
        # replace the special characters so that the file name is valid
        pdf_name = pdf_name.replace('/', '_')
        pdf_name = pdf_name.replace(':', '_')
        pdf_name = pdf_name.replace('?', '')
        pdf_name = pdf_name.replace('$', '')
        return pdf_name
    
    @property
    def pdf_name_with_id_pub(self):
        publication = self.Publication
        # tuncate the publication after "'\d{2}"
        year_match = re.match(r".* '(\d{2})", publication)
        pdf_name = self.pdf_name
        while '__' in pdf_name:
            pdf_name = pdf_name.replace('__', '_')
        if year_match:
            publication = publication[:year_match.end()]
        publication = publication.replace(' ', '')
        if publication.startswith('null'):
            publication = 'arXiv' + publication[4:]
        return f"{self.ID:03d}-[{publication}]{pdf_name}"
        
    # str and display, instead of xxx object at xxx
    def __str__(self):
        return f"{self.Title}"

def search_scholar(info:PaperInfo):
    """
    search google scholar by paper title, get the first result
    """
    # directly search by paper title
    result:dict = scholarly.search_single_pub(info.Title)
    if result is not None:
        info.Authors = result['bib']['author']
        info.Abstract = result['bib']['abstract']
        info.AuthorIDs = result['author_id']
        info.URL = result['pub_url']
        info.PDF = result.get('eprint_url', "")

def download_paper_pdf(idx, len_paper, paper:PaperInfo):
    """ 下载单个论文 PDF """
    pdf_path = os.path.join(PDF_DIR, paper.pdf_name)
    pdf_path_with_id = os.path.join(PDF_DIR, paper.pdf_name_with_id_pub)
    if os.path.exists(pdf_path):
        # rename the file with id
        os.rename(pdf_path, pdf_path_with_id)
    if os.path.exists(pdf_path_with_id):
        return f"[{idx}/{len_paper}] {paper.Title} 已存在，跳过。"
        # return f"[{idx}/{len_paper}] {paper.Title} 已存在，跳过。"
    pdf_path = pdf_path_with_id
    # if not paper.Abstract:  # 需要搜索论文
    #     search_scholar(paper)
    
    if paper.PDF and paper.PDF.startswith("http"):
        print(f"[{idx}/{len_paper}] Processing: {paper.Title}")
        print(f"\tDownloading: {paper.PDF}")
        try:
            response = requests.get(paper.PDF, timeout=10)  # 添加超时设置
            with open(pdf_path, "wb") as f:
                f.write(response.content)
            return f"[{idx}/{len_paper}] {paper.Title} 下载完成"
        except Exception as e:
            return f"[{idx}/{len_paper}] {paper.Title} 下载失败: {e}"
    else:
        return f"[{idx}/{len_paper}] PDF not found for {paper.Title}"


def get_paper_pdf(papers: Dict[int, "PaperInfo"]) -> None:
    """
    并行下载论文 PDF，最多 5 个任务同时运行
    """
    if not os.path.exists(PDF_DIR):
        os.makedirs(PDF_DIR)

    len_paper = len(papers)

    with ThreadPoolExecutor(max_workers=5) as executor:
        futures = {executor.submit(download_paper_pdf, idx, len_paper, paper): paper for idx, paper in enumerate(papers.values())}
        
        for future in as_completed(futures):
            print(future.result())  # 输出每个任务的结果

    print("所有任务完成！")

def save_infos(infos:Dict[int, PaperInfo], output_file:str):
    with open(output_file, 'w') as f:
        for info in infos.values():
            f.write(json.dumps(info.__dict__, ensure_ascii=False) + '\n')

def load_infos(infos:Dict[int, PaperInfo], input_file:str):
    with open(input_file, 'r') as f:
        for line in f:
            info:dict = json.loads(line)
            paper_id = info['ID']
            if paper_id in infos:
                continue
            paper_info = PaperInfo(info)
            infos[paper_id] = paper_info

def main():
    scholarly.logger.setLevel('DEBUG')
    # log to the stdout
    scholarly.logger.addHandler(logging.StreamHandler())
    # use proxy if USE_PROXY is not None
    # if USE_PROXY:
    #     proxygenerator = ProxyGenerator()
    #     # use SCHOLAR_PROXY
    #     proxygenerator.SingleProxy(http=SCHOLAR_PROXY['http'], https=SCHOLAR_PROXY['https'])
    #     scholarly.use_proxy(proxygenerator)
    if not os.path.exists(PDF_DIR):
        os.makedirs(PDF_DIR)
    papers:Dict[int, PaperInfo] = {}
    load_infos(papers, INPUT_FILE)
    print("Total papers: ", len(papers))
    get_paper_pdf(papers)

if __name__ == '__main__':
    main()