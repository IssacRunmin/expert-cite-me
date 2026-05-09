import os
import json
import time

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
import pandas as pd

REPROCESS = False
URL = "https://scholar.google.com/citations?hl=en&user={}"

def main(in_csv: str, out_csv: str, state_file: str):
    # read the in_csv
    in_df = pd.read_csv(in_csv)
    # retrieve the state from the state_file
    if not REPROCESS:
        if os.path.exists(out_csv):
            res_df = pd.read_csv(out_csv)
        if os.path.exists(state_file):
            with open(state_file, "r", encoding="utf-8") as f:
                state = json.load(f)
    else:
        state = {"completed": [], "current": ""}
        # create a new dataframe
        res_df = pd.DataFrame(columns=in_df.columns.to_list()+["url"])
    # 创建一个ChromeOptions实例
    chrome_options = Options()

    # 禁止加载图片
    prefs = {"profile.managed_default_content_settings.images": 2}
    chrome_options.add_experimental_option("prefs", prefs)

    # 将options参数传递给WebDriver的构造函数
    driver = webdriver.Chrome(options=chrome_options)
    for index, row in in_df.iterrows():
        if row["AuthorID"] in state["completed"]:
            continue
        # open the URL
        driver.get(URL.format(row["AuthorID"]))
        # detect reCAPTCHA
        if driver.current_url.startswith('https://www.google.com/sorry/index'):
            print("reCAPTCHA detected")
            break
        # try to find the url in this div
        try:
            # find the element
            verify_element = driver.find_element(By.ID, 'gsc_prf_ivh')
            element = verify_element.find_element(By.CSS_SELECTOR, 'a')
            # get the url
            url = element.get_attribute("href")
        except Exception as e:
            url = ""
            print("Skip")
            state["completed"].append(row["AuthorID"])
            with open(state_file, "w", encoding="utf-8") as f:
                json.dump(state, f, ensure_ascii=False, indent=4)
            continue
        # append to the res_df
        res_df = res_df.append({**row, "url": url}, ignore_index=True)
        # save the state
        state["completed"].append(row["AuthorID"])
        with open(state_file, "w", encoding="utf-8") as f:
            json.dump(state, f, ensure_ascii=False, indent=4)
        # save the res_df
        res_df.to_csv(out_csv, encoding="utf-8", index=False)
    # close the driver
    driver.quit()
    return state

if __name__ == "__main__":
    res_state = {"completed": [], "current": None}
    while len(res_state["completed"]) < 4666:
        main("data/google_citations_filtered.csv", "data/google_citations_homepage.csv", "data/author.json")
        time.sleep(5)
        print("Try again...")