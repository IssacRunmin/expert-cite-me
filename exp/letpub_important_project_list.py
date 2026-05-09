import os
import json
import pandas as pd
import time

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import Select


REPROCESS = True
COLUMNS = ("是否问过", "具体", "人名", "单位", "职称/Title", 
           "优青/杰青/重点项目负责人", "年龄", "几处", "代码", 
           "研究方向", "2023年问的人")
EMAIL = "ourunmin@zju.edu.cn"
PASSWORD = os.environ.get("LETPUB_PASSWORD")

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


def main(out_csv: str, state_file: str) -> dict:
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
        state = {"completed": [], "current": 1}
        res_df = pd.DataFrame(columns=COLUMNS)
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
    time.sleep(2)
    # then go to the grant page
    driver.get("https://www.letpub.com.cn/index.php?page=grant#")
    # sleep for 2 seconds
    time.sleep(3)
    # find the select button with id addcomment_s1_advanced
    addcomment_s1_advanced_select = Select(driver.find_element(By.ID, "addcomment_s1_advanced"))
    # select the option with value F
    addcomment_s1_advanced_select.select_by_value("F")

    # find the select button with id startTime
    start_time_select = Select(driver.find_element(By.ID, "startTime"))
    # select the year 2021
    start_time_select.select_by_value("2021")
    # find the select button with id endTime
    end_time_select = Select(driver.find_element(By.ID, "endTime"))
    # select the year 2022
    end_time_select.select_by_value("2022")
    # find the select button with id subcategory
    subcategory_select = Select(driver.find_element(By.ID, "subcategory"))
    # select the category "重点项目"
    subcategory_select.select_by_value("重点项目")
    # find the select button with id submit
    submit_button = driver.find_element(By.ID, "submit")
    # click the submit button
    # submit_button.click()
    # execute the onclick event of the button
    driver.execute_script("checksubmit('advanced', 'list', 1); return false;")
    # find the total page number after the input
    # sleep for 5 seconds
    time.sleep(1)
    # find the form element
    form_element = driver.find_element(By.NAME, "jumppagecommentform")
    # get the text of the form element
    form_text = form_element.text
    # extract the total page number from the text
    total_pages = int(form_text.split('/')[1].replace('页)', ''))
    print(f"Total pages: {total_pages}")

    
    # input the page number
    page_num = state["current"]
    # for current page number to total pages
    for page_num in range(page_num, total_pages+1):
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
        time.sleep(5)
        # find all tr elements
        # tr_elements = driver.find_elements(By.CSS_SELECTOR, "tr[style='background:#EFEFEF;']")
        # get the table with class table_yjfx
        # using lambda to get the element
        table_element = lambda : lambda_func(driver, By.CLASS_NAME, "table_yjfx")
        tr_elements = lambda :lambda_func(table_element(), By.TAG_NAME, "tr", True)
        # for each tr element
        for i in range(len(tr_elements())):
            # 获取当前的tr元素
            tr_element = lambda :tr_elements()[i]
            style = ""
            try:
                style = tr_element().get_attribute('style')
            except Exception as e:
                pass
            # 检查当前tr元素的样式
            if style or tr_element().get_attribute('style'):
                project_name = ''
                # 如果当前元素不是最后一个元素，那么获取下一个元素
                if i < len(tr_elements()) - 1:
                    next_tr_element = lambda: tr_elements()[i + 1]
                    try:
                        # 获取下一个元素的第一个td元素
                        td_element = next_tr_element().find_elements(By.TAG_NAME, "td")[1]
                    except Exception as e:
                        time.sleep(0.2)
                        td_element = next_tr_element().find_elements(By.TAG_NAME, "td")[1]
                    # 获取项目名称
                    project_name = td_element.text
                # find all td elements within the tr element
                td_elements = tr_element().find_elements(By.TAG_NAME, "td")
                if not td_elements:
                    continue
                # extract the name and affiliation
                name = td_elements[0].text
                affiliation = td_elements[1].text
                print(f"Name: {name}, Affiliation: {affiliation}, Project: {project_name}")
            
                # add the name and affiliation to the res_df
                res_df = res_df.append({
                    "人名": name,
                    "单位": affiliation,
                    "优青/杰青/重点项目负责人": project_name
                }, ignore_index=True)
        # update the state
        state["current"] = page_num
        # save the state
        with open(state_file, "w", encoding="utf-8") as f:
            json.dump(state, f)
        # save the res_df
        res_df.to_csv(out_csv, encoding="utf-8", index=False)
    

if __name__ == "__main__":
    main("data/important_project.csv", "data/states/important.json")