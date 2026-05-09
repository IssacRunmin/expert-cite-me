import os
import json
import time
import random
import requests
import re

import pandas as pd
from selenium import webdriver
from selenium.webdriver import ActionChains
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.common.exceptions import NoSuchElementException

REPROCESS = False
COLUMNS = ("是否问过", "具体", "人名", "单位", "职称/Title", 
           "优青/杰青/重点项目负责人", "年龄", "几处", "代码", 
           "研究方向", "2023年问的人")
URL = "https://www.x-mol.com/university/searchTutor/complex?name={name}&university={university}&research=&area="

RE_SPLIT_COMPANYS = [re.compile(r"(.*大学).*学院"), 
                     re.compile(r"(.*科学院).*所"),
                     re.compile(r"(.*科学院).*研究院"),
                     re.compile(r"(.*大学)（.*"),]
MATCH_RATE = 0.8 # 90% match rate of university

def main(in_csv:str, out_csv:str, state_file:str) -> dict:
    do_load = False
    if not REPROCESS:
        # if the out_csv exists, read it
        if os.path.exists(out_csv):
            res_df = pd.read_csv(out_csv)
            do_load = True
        if os.path.exists(state_file):
            with open(state_file, "r", encoding="utf-8") as f:
                state = json.load(f)
            do_load = True
    if not do_load:
        state = {"completed": [], "failed": [], "reason": "begin"}
        res_df = pd.DataFrame(columns=COLUMNS)
    in_pd = pd.read_csv(in_csv)
    # create a new ChromeOptions instance
    chrome_options = Options()
    # set the no image preference
    prefs = {"profile.managed_default_content_settings.images": 2}
    chrome_options.add_experimental_option("prefs", prefs)
    # create a new WebDriver instance
    driver = webdriver.Chrome(options=chrome_options)

    for index, row in in_pd.iterrows():
        if row["人名"] in state["completed"]:
            continue
        # split the company
        company_query = row["单位"]
        for re_company in RE_SPLIT_COMPANYS:
            match = re_company.match(company_query)
            if match:
                company_query = match.group(1)
                break
        # update the company
        row["单位"] = company_query
        query_url = URL.format(name=row["人名"], university=company_query)
        # open the xmol search
        driver.get(query_url)
        try:
            # get the results
            result_div = driver.find_element(By.CLASS_NAME, "teacher-search-list")
        except NoSuchElementException as e:
            # confirm if the captcha is detected
            if "为了保护X-MOL系统安全" in driver.find_element(By.ID, "wrapper").text:
                print("Captcha detected, quit ...")
                break
                # get the slider
                slider = driver.find_element(By.ID, "nc_1_n1z")
                # get the slider width
                width = driver.find_element(By.ID, "nc_1__scale_text").size["width"]
                # get the distance
                distance = width - 10
                # get the track
                tracks = get_track(distance)
                # move the slider
                move_to_gap(driver, slider, tracks)
                # wait for a while
                time.sleep(1)
                # refresh the page
                driver.get(query_url)
                result_div = driver.find_element(By.CLASS_NAME, "teacher-search-list")
        # we just search the first page
        # next is the '<a href' element
        a_tags = result_div.find_elements(By.TAG_NAME, "a")
        found = False
        # for each result
        for a_tag in a_tags:
            # get the info
            info_spans = a_tag.find_elements(By.TAG_NAME, "span")
            name = info_spans[0].text
            if name != row["人名"]:
                continue
            company_span = info_spans[4]
            # extract match
            found = company_query in company_span.text
            if not found:
                # calculate the match rate
                font_elems = company_span.find_elements(By.TAG_NAME, "font")
                if len(font_elems) == 0:
                    found = False
                else:
                    match_len = sum([len(font_elem.text) for font_elem in font_elems])
                    found = match_len / len(company_query) > MATCH_RATE
            if not found:
                continue
            department = info_spans[5].text
            title = info_spans[1].text
            interest_p = a_tag.find_element(By.TAG_NAME, "p")
            research_interests = interest_p.text
            research_interests = research_interests.replace("研究领域：", "").strip()[:100]
            url = a_tag.get_attribute("href")
            # update the row
            row["单位"] = company_span.text
            row["职称/Title"] = title + '，' + department
            row["研究方向"] = research_interests + '｜' + \
                row["研究方向"] if not pd.isna(row["研究方向"]) else ""
            row["具体"] = url
            break
        if not found:
            state["failed"].append(row["人名"])
        res_df = res_df.append(row, ignore_index=True)
        state["completed"].append(row["人名"])
        # save the state to state_file
        with open(state_file, "w", encoding="utf-8") as f:
            json.dump(state, f, ensure_ascii=False, indent=4)
        # save the res_df
        res_df.to_csv(out_csv, encoding="utf-8", index=False)
        # sleep for a while (0~1 sec)
        time.sleep(random.random() * 3)
    driver.quit()

if __name__ == "__main__":
    # main("data/important_2023_code.csv", "data/important_2023_info.csv", "data/states/important_2023_info_state.json")
    # main("data/funding_100_code.csv", "data/funding_100_info.csv", "data/states/funding_100_info.json")
    main("data/ccf_member_code.csv", "data/ccf_member_info.csv", "data/states/ccf_member_info.json")
