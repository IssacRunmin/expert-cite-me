# -*- coding: utf-8 -*-

"""cohere_query_oversea.py

This script is used to search for the relevant description of 
“Excellent Young Scientists Fund Program (Overseas)” in the webpage 
of scientists.

"""

import os
import json

from urlextract import URLExtract
import cohere
import pandas as pd


REPROCESS = False
RANDOM_PICK = False
SYSTEM_PROMPT = """
You are the Detector of “Excellent Young Scientists Fund Program (Overseas)”, a tool specifically designed to search for and evaluate the homepages of scientists. You are required to search for relevant description of “Excellent Young Scientists Fund Program (Overseas)” in the homepage of scientists. **Only if there is relevant description, return "Yes", otherwise, return "No".**

**You will definitely respond to questions in the following JSON format:**

Example 1:

{
    "Judgment": "Yes",              # if relevant description of “Excellent Young Scientists Fund Program (Overseas)” is in the homepage
    "Reference Source": "......",   # Complete URL
    "Excerpt from Reference": "......"   # Description of Excellent Young Scientists Fund Program (Overseas)
}
Example 2:
{
    "Judgment": "No",
    "Reference Source": "......",   # Scientist's homepage
    "Excerpt from Reference": "None"  
}
"""
USER_PROMPT = "search for relevant homepages and introduction of ``{}'', and answer whether he/she got Excellent Young Scientists Fund Program (Overseas)"
COHERE_API_KEY = os.getenv("COHERE_API_KEY")

def main(in_csv: str, out_csv: str, state_file:str):
    # read from in_csv
    in_df = pd.read_csv(in_csv)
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
        # create a new dataframe
        res_df = pd.DataFrame(columns=in_df.columns.to_list()+["Answer", "url", "excerpt", "full"])
        state = {"completed": [], "current": ""}
    # create a new Zhipuai instance
    client = cohere.Client(COHERE_API_KEY)
    extractor = URLExtract()
    if RANDOM_PICK:
        in_df = in_df.sample(frac=1).reset_index(drop=True)
    total_len = len(in_df)
    error_count = 0
    for index, row in in_df.iterrows():
        if row["AuthorID"] in state["completed"]:
            continue
        # get the name
        name = row["Name"] if not pd.isna(row["Name"]) else ""
        # get the department
        department = row["Department"] if not pd.isna(row["Department"]) else ""
        print(f'{index} / {total_len}: ')
        try:
            response = client.chat(
                chat_history=[],
                message=SYSTEM_PROMPT + USER_PROMPT.format(name + " " + department),
                # perform web search before answering the question. You can also use your own custom connector.
                connectors=[{"id": "web-search"}],
            )
        except Exception as e:
            print(e)
            print("Skip")
            error_count += 1
            if error_count > 5:
                break
            continue
        error_count = 0
        res_text = response.text
        res_text = res_text.replace('```json', '')
        res_text = res_text.replace('```', '')
        # try to parse json
        try:
            res_json = json.loads(res_text)
            url = res_json["Reference Source"]
            judgement = res_json["Judgment"]
            excerpt = res_json["Excerpt from Reference"]
        except json.JSONDecodeError or KeyError:
            urls = extractor.find_urls(res_text)
            url = urls[0] if urls else ""
            judgement = "Yes" if '"Yes"' in res_text else "No"
            excerpt = ""
        except Exception as e:
            print(e)
            print("Skip")
            continue
        # store into res_df, with new column "Answer", "url", "full"
        row["Answer"] = judgement
        row["url"] = url
        row["excerpt"] = excerpt
        row["full"] = res_text
        # append to res_pd
        res_df = res_df.append(row, ignore_index=True)
        # save to csv file
        res_df.to_csv(out_csv, encoding="utf-8", index=False)
        # save the state to state_file
        state["completed"].append(row["AuthorID"])

        with open(state_file, "w", encoding="utf-8") as f:
            json.dump(state, f, ensure_ascii=False, indent=4)

if __name__ == "__main__":
    main("data/google_citations_no_homepage.csv", "data/cohere_search.csv", "data/cohere_search.json")
    # main("data/excellence_oversea_manual.csv", "data/cohere_oversea_manual_search.csv", "data/cohere_oversea_search.json")