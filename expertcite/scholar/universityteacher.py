import os
import json
import time

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options

import pandas as pd

VIEW_ORG_URL = "https://scholar.google.com/citations?view_op=view_org&hl=en&org={org_id}"
ORGS = {
    "清华大学": "15442380624744264287",
    "北京航空航天大学": "4195491161237271030",
    "电子科技大学": "9610860646987207346",
    "北京大学": "10725744176602846184",
    "西电": "7894660600211250002",
    "东南大学": "5111565628253151701",
    "中国科学技术大学": "8123924430127665534",
    "哈尔滨工业大学": "4726995703083099959",
    "南京大学": "8752502527516415164",
    "北京交通大学": "1222751915833449310",
    "北京邮电大学": "8426264526679338639",
    "西安交通大学": "12584268802548929965",
    "武汉大学": "5183021838615386716",
    "复旦大学": "13545734643759689096",
    "西北工业大学": "2166244186090602603",
    "东北大学": "4560557709984851732",
    "上海交通大学": "11817969702535318711",
    "国防科技大学": "11392428487615116099",
    "中国科学院大学": "16853398057353869326",
    "中山大学": "8846640109879222335"
}
COLUMNS = ("Orgnization", "Name", "Department", "Citations", "Interests", "AuthorID")
NEXT_ONCLICK = ""
FLUSH_SIZE = 10

def main(out_csv: str, out_interest: str, state_file: str) -> dict:
    if os.path.exists(state_file):
        # load state from json file
        with open(state_file, 'r', encoding='utf-8') as f:
            state = json.load(f)
        # also read the csv file
        res_df = pd.read_csv(out_csv)
        # also load the interests set
        with open(out_interest, 'r', encoding='utf-8') as f:
            interests = set(json.load(f))
    else:
        state = {"completed": [], "current": None}
        res_df = pd.DataFrame(columns=COLUMNS)
        interests = set()
    # driver = webdriver.Chrome()
    # # 创建一个ChromeOptions实例
    # chrome_options = Options()
    # # 设置用户数据目录
    # chrome_options.add_argument("/Users/issacrunmin/Library/Application Support/Google/Chrome/Default")
    # # 将options参数传递给WebDriver的构造函数
    # driver = webdriver.Chrome(options=chrome_options)
    # 创建一个ChromeOptions实例
    chrome_options = Options()

    # 禁止加载图片
    prefs = {"profile.managed_default_content_settings.images": 2}
    chrome_options.add_experimental_option("prefs", prefs)

    # 将options参数传递给WebDriver的构造函数
    driver = webdriver.Chrome(options=chrome_options)
    flush_count = 0
    current_data = []
    is_first = True
    is_captcha = False
    for org, org_id in ORGS.items():
        if not org_id or org in state["completed"]:
            continue
        if state["current"] and is_first:
            # url is like "window.location='xxx'", 
            # so we need to split the string to get the url
            current_url = state["current"]
            current_url = current_url.split("'")[1]
            # add the head
            current_url = current_url.replace('\\x3d', '=')
            current_url = current_url.replace('\\x26', '&')
            current_url = "https://scholar.google.com" + current_url
            driver.get(current_url)
        else:
            driver.get(VIEW_ORG_URL.format(org_id=org_id))
        is_first = False
        is_not_last_page = True
        try:
            while is_not_last_page:
                # detect reCAPTCHA
                if driver.current_url.startswith('https://www.google.com/sorry/index'):
                    print('reCAPTCHA detected, please solve it manually.')
                    is_captcha = True
                    break
                body_div = driver.find_element(By.ID, 'gs_bdy_ccl')
                # find the div inside the body_div with class gsc_1usr
                user_divs = body_div.find_elements(By.CLASS_NAME, 'gsc_1usr')
                # given each 
                for user_div in user_divs:
                    # 获取Name
                    name_element = user_div.find_element(By.CSS_SELECTOR, 'h3.gs_ai_name')
                    name = name_element.text

                    # 获取AuthorID
                    author_id_element = user_div.find_element(By.CSS_SELECTOR, 'a[href*="user="]')
                    author_id_url = author_id_element.get_attribute('href')
                    author_id = author_id_url.split('=')[-1]

                    # 获取Department
                    department_element = user_div.find_element(By.CLASS_NAME, 'gs_ai_aff')
                    department = department_element.text

                    # 获取Citations
                    citations_element = user_div.find_element(By.CLASS_NAME, 'gs_ai_cby')
                    citations = citations_element.text.split(':')[-1]
                    # still got cite by XXX, get the number
                    citations = int(citations.split(' ')[-1]) if citations else 0
                    # 获取Interests
                    interests_elements = user_div.find_elements(By.CLASS_NAME, 'gs_ai_one_int')
                    interest_parts = [interest.text for interest in interests_elements]
                    interests_str = ', '.join(interest_parts)
                    # update the interests set with list
                    interests.update(interest_parts)
                    # 创建一个新的DataFrame来存储当前的数据
                    current_data.append({'Orgnization': org, 'Name': name, 
                                        'Department': department, 'Citations': citations, 
                                        'Interests': interests_str, 'AuthorID': author_id})
                    # 使用concat来添加新的行
                    # res_df = pd.concat([res_df, current_data], ignore_index=True)
                # click the next button
                next_page_button = driver.find_element(By.CSS_SELECTOR, 'button.gs_btnPR.gs_in_ib.gs_btn_half.gs_btn_lsb.gs_btn_srt.gsc_pgn_pnx')
                is_not_last_page = next_page_button.is_enabled()
                if is_not_last_page:
                    # print the button url with onclick attribute
                    next_url = next_page_button.get_attribute('onclick')
                    state["current"] = next_url
                    next_page_button.click()
                flush_count += 1
                if flush_count >= FLUSH_SIZE:
                    cur_frmae = pd.DataFrame(current_data)
                    res_df = pd.concat([res_df, cur_frmae], ignore_index=True)
                    current_data = []
                    # save to csv file
                    res_df.to_csv(out_csv, encoding='utf-8', index=False)
                    # save the state using json
                    with open(state_file, 'w', encoding='utf-8') as f:
                        json.dump(state, f, ensure_ascii=False, indent=4)
                    # save the interests set
                    with open(out_interest, 'w', encoding='utf-8') as f:
                        json.dump(list(interests), f, ensure_ascii=False)
                    flush_count = 0
            state["completed"].append(org)
        except Exception as e:
            print(e)
            break
        if is_captcha:
            break
    return state


if __name__ == '__main__':
    res_state = {"completed": [], "current": None}
    while len(res_state["completed"]) < len(ORGS):
        res_state = main('data/google_citations.csv', 'data/interests.json', 'data/state.json')
        time.sleep(10)
        print("Try again...")
        # print(res_state)
    # main('data/google_citations.csv', 'data/interests.json', 'data/state.json')