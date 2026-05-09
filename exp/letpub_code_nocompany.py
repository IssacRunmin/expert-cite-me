import os
import re
import json
import time
from collections import defaultdict

import pandas as pd
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import Select
from selenium.common.exceptions import StaleElementReferenceException, \
    UnexpectedAlertPresentException, NoSuchElementException

PROJECT = "zhongyi" #  
REPROCESS = False
COLUMNS = ("是否问过", "具体", "人名", "单位", "职称/Title", 
           "优青/杰青/重点项目负责人", "年龄", "几处", "代码", 
           "研究方向", "2023年问的人")
EMAIL = "ourunmin@zju.edu.cn"
PASSWORD = os.environ.get("LETPUB_PASSWORD")
RE_CODE = re.compile(r"二级：([a-zA-Z]\d+)")
RE_CODE_NAME = re.compile(r"二级：(.+)，")
RE_CODE_CHU = re.compile(r"F0(\d)")

def lambda_func(element, by, value, ret_list=False):
    fail_count = 0
    while True:
        try:
            if ret_list:
                return element.find_elements(by, value)
            return element.find_element(by, value)
        except Exception as e:
            fail_count += 1
            if fail_count > 30:
                return None
            time.sleep(0.5)


def main(in_csv:str, out_csv: str, state_file: str) -> dict:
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
        state = {"completed": [], "current": 1, "reason": "begin"}
        res_df = pd.DataFrame(columns=COLUMNS)
    in_pd = pd.read_csv(in_csv)
    # create a new ChromeOptions instance
    chrome_options = Options()
    # set the no image preference
    prefs = {"profile.managed_default_content_settings.images": 2}
    chrome_options.add_experimental_option("prefs", prefs)
    # create a new WebDriver instance
    driver = webdriver.Chrome(options=chrome_options)
    # open the google scholar website
    # <a class="notel" href="https://www.letpub.com.cn/index.php?page=login">登录</a>
    driver.get("https://www.letpub.com.cn/index.php?page=login")
    # find the input box with id "email"
    email_input = driver.find_element(By.ID, "email")
    # input the email
    email_input.send_keys(EMAIL)
    # find the input box with id "password"
    password_input = driver.find_element(By.ID, "password")
    # input the password
    password_input.send_keys(PASSWORD)
    # find the submit button and click it
    driver.execute_script("login();")
    # sleep for 2 seconds
    time.sleep(1)
    # then go to the grant page
    driver.get("https://www.letpub.com.cn/index.php?page=grant#")
    # sleep for 2 seconds
    time.sleep(3)
    # try to find the adverstisement
    try:
        driver.find_element(By.CLASS_NAME, "layui-layer-close").click()
    except Exception as e:
        pass
    # find the select button with id addcomment_s1_advanced
    # addcomment_s1_advanced_select = Select(driver.find_element(By.ID, "addcomment_s1_advanced"))
    # # select the option with value F
    # addcomment_s1_advanced_select.select_by_value("F")
    
    driver.execute_script(";")
    # find the select button with id startTime
    start_time_select = Select(driver.find_element(By.ID, "startTime"))
    # select the year 2021
    start_time_select.select_by_value("2000")
    # find the select button with id endTime
    end_time_select = Select(driver.find_element(By.ID, "endTime"))
    
    # select the year 2022
    end_time_select.select_by_value("2023")
    total_len = len(in_pd)
    state["reason"] = "begin"
    try:
        for index, row in in_pd.iterrows():
            print(f"{index} / {total_len}: ", end="")
            if row["人名"] in state["completed"]:
                print("Skip")
                continue
            # find the input box with id "person"
            person_input = driver.find_element(By.ID, "person")
            # clear the input box
            person_input.clear()
            # input the name
            person_input.send_keys(row["人名"])
            # find the input box with id "company"
            # company_input = driver.find_element(By.ID, "company")
            # # clear the input box
            # company_input.clear()
            # # input the company
            # company_input.send_keys(row["单位"])
            # find the select with id "addcomment_s1_advanced"
            addcomment_s1_advanced_select = Select(driver.find_element(By.ID, "addcomment_s1_advanced"))
            # select the option with value "F"
            addcomment_s1_advanced_select.select_by_value("F")
            while True:
                # execute the onclick event of the button
                driver.execute_script("checksubmit('advanced', 'list', 1); return false;")
                # sleep for 2 second
                time.sleep(2)
                # find the div inside the dict div
                search_result_text = driver.find_element(By.ID, "searchresult_section").text
                # check result:
                # if the div contains "未找到", then skip
                if "0条相关记录" in search_result_text[:100]:
                    print("No result")
                    state["completed"].append(row["人名"])
                    row["代码"] = "0Result"
                    # save the state
                    with open(state_file, "w", encoding="utf-8") as f:
                        json.dump(state, f)
                    # add the row to res_df
                    res_df = res_df.append(row, ignore_index=True)
                    # save the res_df
                    res_df.to_csv(out_csv, encoding="utf-8", index=False)
                # if banned, break
                if "请求后台数据过于频繁" in search_result_text[:100]:
                    print("Banned")
                    # state["reason"] = "banned"
                    time.sleep(60)
                    continue
                break
            if "0条相关记录" in search_result_text:
                continue
            # find div with id dict
            # dict_div = driver.find_element(By.ID, "dict")
            # find the form element
            form_element = driver.find_element(By.NAME, "jumppagecommentform")
            # get the text of the form element
            form_text = form_element.text
            try:
                # extract the total page number from the text
                total_pages = int(form_text.split('/')[1].replace('页)', ''))
            except Exception as e:
                total_pages = 1
            print(f"Total pages: {total_pages}")
            codes = set()
            chus = set()
            code_names = set()
            for page_num in range(1, total_pages+1):
                if page_num != 1:
                    # get the input with name jumppagecommentvalue
                    jumppagecommentvalue_input = driver.find_element(By.NAME, "jumppagecommentvalue")
                    # clear the input
                    jumppagecommentvalue_input.clear()
                    time.sleep(0.2)
                    # go to the page
                    jumppagecommentvalue_input.send_keys(page_num)
                    # find the submit button
                    # execute the onclick event of the button
                    driver.execute_script("checksubmit('advanced', 'list', document.jumppagecommentform.jumppagecommentvalue.value); return false;")
                    time.sleep(3)
                # find all tr elements in table body
                tr_elements = driver.find_element(By.CLASS_NAME, "table_yjfx").find_elements(By.TAG_NAME, "tr")
                name_company_dict = {}
                company = None
                for i in range(len(tr_elements)):
                    text = tr_elements[i].text
                    if row["人名"] in text:
                        # extract company name
                        company = text.split(" ")[1]
                        if company not in name_company_dict:
                            name_company_dict[company] = {"chus": set(), "codes": set(), "code_names": set()}
                    if '学科代码' in text:
                        # get the code
                        res = RE_CODE.search(text)
                        if res:
                            code = res.group(1)
                            res_chu = RE_CODE_CHU.search(code)
                            if res_chu:
                                # chus.add(res_chu.group(1))
                                name_company_dict[company]["chus"].add(res_chu.group(1))
                            # codes.add(code)
                            name_company_dict[company]["codes"].add(code)
                    if '学科分类' in text:
                        # get the code name
                        res = RE_CODE_NAME.search(text)
                        if res:
                            code_name = res.group(1)
                            # code_names.add(code_name)
                            name_company_dict[company]["code_names"].add(code_name)
                        
            # code_str = ",".join(codes) if codes else ""
            # chu_str = ",".join(chus) if chus else ""
            # code_name_str = "，".join(code_names) if code_names else ""
            # print(f"Codes: {code_str}")
            # # change the row to set the "代码"
            # row["代码"] = code_str
            # # change the row to set the "几处"
            # row["几处"] = chu_str
            # # change the row to set the "研究方向"
            # row["研究方向"] = code_name_str
            # # add the row to res_df
            # res_df = res_df.append(row, ignore_index=True)
            for company, value in name_company_dict.items():
                row["单位"] = company
                row["代码"] = ",".join(value["codes"]) if value["codes"] else ""
                row["几处"] = ",".join(value["chus"]) if value["chus"] else ""
                row["研究方向"] = "，".join(value["code_names"]) if value["code_names"] else ""
                res_df = res_df.append(row, ignore_index=True)
            # update the state
            state["completed"].append(row["人名"])
            # save the state
            with open(state_file, "w", encoding="utf-8") as f:
                json.dump(state, f)
            # save the res_df
            res_df.to_csv(out_csv, encoding="utf-8", index=False)
    except StaleElementReferenceException as e:
        state["reason"] = "stale"
    except UnexpectedAlertPresentException as e:
        state["reason"] = "alert"
    except NoSuchElementException as e:
        state["reason"] = "noelement"
    driver.quit()
    if state["reason"] == "begin":
        state["reason"] = "completed"
    return state

if __name__ == "__main__":
    # main("data/important_project.csv", "data/important_project_code.csv", "data/states/important_code.json")
    # main("data/youqing_project_0501.csv", "data/youqing_project_0501_code.csv", "data/states/youqing_code.json")
    # main("data/youqing_project_2022.csv", "data/youqing_project_2022_code.csv", "data/states/youqing_2022_code.json")
    res_state = {"completed": [], "current": None, "reason": "begin"}
    while res_state["reason"] != "completed":
        if res_state["reason"] == "banned":
            time.sleep(10)
        elif res_state["reason"] == "stale" or res_state["reason"] == "alert":
            time.sleep(1)
        # res_state = main("data/important_2023.csv", "data/important_2023_code.csv", "data/states/important_2023_code.json")
        # res_state = main("data/CCFmember.csv", "data/ccf_member_code.csv", "data/states/ccf_member_code.json")
        # res_state = main("data/comm_society.csv", "data/comm_society_code.csv", "data/states/comm_society_code.json")
        res_state = main(f"data/{PROJECT}.csv", f"data/{PROJECT}_code.csv", f"data/states/{PROJECT}_code.json")
        ...
        # time.sleep(10)
