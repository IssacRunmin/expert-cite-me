import os
import requests
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Dict, List, Any, Union
from collections import defaultdict
import json
import logging
import copy
from bs4 import BeautifulSoup


import selenium
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.chrome.options import Options

from scholary_get_paper import PaperInfo, load_infos

PARENT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PDF_DIR = os.path.join(PARENT_DIR, "data", "papers")
INPUT_FILE = os.path.join(PARENT_DIR, "data",  "Results_WenyuanXu.jsonl")
USE_PROXY = False
PDF_PROXY = {
    "http": "http://runmin:db2013@127.0.0.1:7082",
    "https": "http://runmin:db2013@127.0.0.1:7082"
}


def download_ieee_pdf(driver, document_url, save_path) -> str:
    """
    Downloads a PDF from IEEE Xplore given the document URL using Selenium.
    
    Args:
        document_url (str): The URL of the IEEE Xplore document.
        save_path (str): Path to save the downloaded PDF.
    """
    pdf_url = None
    try:
        print(f"\tLooking: {document_url}")
        
        driver.get(document_url)
        
        time.sleep(5)  # Allow time for page to load
        
        pdf_meta = driver.find_element(By.NAME, "citation_pdf_url")
        pdf_url = pdf_meta.get_attribute("content") if pdf_meta else None
        
        if pdf_url and pdf_url.startswith('http'):
            print(f"\tDownloading: {pdf_url}")
            session = requests.Session()
            
            if USE_PROXY:
                pdf_response = session.get(pdf_url, timeout=10, proxies=PDF_PROXY)
            else:
                pdf_response = session.get(pdf_url, timeout=10)
            
            pdf_response.raise_for_status()
            
            with open(save_path, 'wb') as pdf_file:
                pdf_file.write(pdf_response.content)
            print(f'PDF downloaded successfully: {save_path}')
        else:
            print('PDF URL not found on the page.')
    except Exception as e:
        print(f'\tError: {e}')
    return pdf_url


def download_acm_pdf(driver, document_url, save_path='document.pdf'):
    """
    Downloads a PDF from ACM Digital Library given the document URL.
    
    Args:
        document_url (str): The URL of the ACM Digital Library document.
        save_path (str): Path to save the downloaded PDF.
    """
    session = requests.Session()
    pdf_url = None
    try:
        print(f"\tLooking: {document_url}")
        if USE_PROXY:
            response = session.get(document_url, timeout=10, proxies=PDF_PROXY)
        else:
            response = session.get(document_url, timeout=10)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.content, 'html.parser')
        pdf_link = soup.find('a', {'title': 'Download Full Text PDF'})
        
        if pdf_link and 'href' in pdf_link.attrs:
            pdf_url = pdf_link['href']
            if not pdf_url.startswith('http'):
                pdf_url = f"https://dl.acm.org{pdf_url}"
            print(f"\tDownloading: {pdf_url}")
            if USE_PROXY:
                pdf_response = session.get(pdf_url, timeout=10, proxies=PDF_PROXY)
            else:
                pdf_response = session.get(pdf_url, timeout=10)
            pdf_response.raise_for_status()
            
            with open(save_path, 'wb') as pdf_file:
                pdf_file.write(pdf_response.content)
            print(f'PDF downloaded successfully: {save_path}')
        else:
            print('PDF URL not found on the page.')
    except requests.exceptions.RequestException as e:
        print(f'\tError: {e}')
    return pdf_url


def download_pdfs(infos:Dict[str, PaperInfo]):
    options = Options()
    options.add_argument("--headless")
    options.add_argument("--disable-gpu")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    if USE_PROXY:
        options.add_argument(f"--proxy-server={PDF_PROXY['http']}")
    driver = webdriver.Chrome(options=options)
    for title, info in infos.items():
        if not info.PDF:
            continue
        driver.get(info.PDF)
        driver.implicitly_wait(10)
        try:
            pdf = driver.find_element(By.TAG_NAME, "embed")
            pdf_url = pdf.get_attribute("src")
            pdf = requests.get(pdf_url)
            with open(os.path.join(PDF_DIR, f"{title}.pdf"), "wb") as f:
                f.write(pdf.content)
        except selenium.common.exceptions.NoSuchElementException:
            logging.error(f"Cannot find pdf for {title}")
    driver.quit()


def main():
    papers:Dict[int, PaperInfo] = {}
    # load the paper info
    infos = load_infos(papers, INPUT_FILE)
    # download the pdfs
    download_pdfs(infos)


if __name__ == "__main__":
    main()