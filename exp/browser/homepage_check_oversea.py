import os
import json
import time

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
import pandas as pd


REPROCESS = False
YOUQING_KEYWORD = ["Excellent Young Scientists", "优青", "优秀青年"]
KEYWORDS = ["海外", "Oversea"]
RANDOM_PICK = False

def main(in_csv: str, out_csv: str, state_file: str, homepage_dir:str):
    # read the in_csv
    in_df = pd.read_csv(in_csv)
    # retrieve the state from the state_file
    do_load = False
    if not REPROCESS:
        if os.path.exists(out_csv):
            res_df = pd.read_csv(out_csv)
            do_load = True
        if os.path.exists(state_file):
            with open(state_file, "r", encoding="utf-8") as f:
                state = json.load(f)
            do_load = True
    if not do_load:
        state = {"completed": [], "skip": []}
        # create a new dataframe
        res_df = pd.DataFrame(columns=in_df.columns.to_list()+["youqing", "oversea", "oversea_youqing"])
    # 创建一个ChromeOptions实例
    chrome_options = Options()

    # 禁止加载图片
    prefs = {"profile.managed_default_content_settings.images": 2}
    chrome_options.add_experimental_option("prefs", prefs)

    # 将options参数传递给WebDriver的构造函数
    driver = webdriver.Chrome(options=chrome_options)
    # set timeout to 10 seconds
    driver.set_page_load_timeout(10)
    for index, row in in_df.iterrows():
        if row["AuthorID"] in state["completed"]:
            continue
        # open the URL
        # if cannot get skip it
        try:
            driver.get(row["url"])
            # save the webpage into homepage_dir
            page_source = driver.page_source
        except Exception as e:
            print(e)
            print("Skip")
            state["completed"].append(row["AuthorID"])
            state["skip"].append(row["AuthorID"])
            with open(state_file, "w", encoding="utf-8") as f:
                json.dump(state, f)
            continue
        
        with open(f"{homepage_dir}/{row['AuthorID']}.html", "w") as f:
            f.write(page_source)
        # search whole page for keywords
        try:
            full_text = driver.find_element(By.TAG_NAME, 'body').text
        except Exception as e:
            full_text = page_source
        is_youqing = any([keyword in full_text for keyword in YOUQING_KEYWORD])
        is_oversea = any([keyword in full_text for keyword in KEYWORDS])
        is_oversea_youqing = is_youqing and is_oversea

        # append to the res_df
        res_df = res_df.append({**row, "youqing": is_youqing, 
                                "oversea": is_oversea, 
                                "oversea_youqing": is_oversea_youqing}, 
                                ignore_index=True)
        # save the res_df
        res_df.to_csv(out_csv, index=False)
        # save the state
        state["completed"].append(row["AuthorID"])
        with open(state_file, "w", encoding="utf-8") as f:
            json.dump(state, f)
        
    # close the driver
    driver.quit()
    return state

if __name__ == "__main__":

    main("data/google_citations_homepage.csv", "data/homepage_check.csv", "data/homepage.json", "data/homepages")