import os
import json
from typing import List, Dict

from scholarly import scholarly
import pandas as pd

CSV_FILE = '/Users/issacrunmin/Documents/Lab/Other/申请/2025JQ2/WenyuanXu_CiteNumUpdate.csv'
CSV_OUT = '/Users/issacrunmin/Documents/Lab/Other/申请/2025JQ2/WenyuanXu_v2.csv'

JSON_FILE = '/Users/issacrunmin/Documents/Lab/Other/申请/2025JQ2/WenyuanXu.json'

df = pd.read_csv(CSV_FILE)

INFOS:Dict[str, dict] = {}
if os.path.exists(JSON_FILE):
    with open(JSON_FILE, 'r') as f:
        INFOS = json.load(f)

df["VenueType"] = "Unknown"

total_num = len(df[df["对应创新点"].notnull()])
for idx, row in df.iterrows():
    title:str = row['Title']
    if title.endswith("."):
        title = title[:-1]
    if pd.isnull(row["对应创新点"]):
        continue
    if title not in INFOS:
        continue
        try:
            result:dict = scholarly.search_single_pub(title)
        except Exception as e:
            print(f"Error: {title}")
            continue
        if result is not None:
            INFOS[title] = result
            with open(JSON_FILE, 'w') as f:
                json.dump(INFOS, f, indent=4)
            print(f"[{idx:02d}/{total_num:02d}] {title} - {cnum}")
    result = INFOS[title]
    cnum = INFOS[title].get('num_citations', row["Citations"])
    # update the Citation column
    df.loc[idx, "Citations"] = cnum

    # update the Venue column
    venue = result.get("bib", {}).get("venue", "").lower()
    conference_keywords = ["conference", "symposium", "proceedings", "workshop", "usenix", "icml", "neurips", "cvpr", "iclr"]
    journal_keywords = ["journal", "transactions", "nature", "science", "letters", "review"]
    if any([keyword in venue for keyword in conference_keywords]):
        df.loc[idx, "VenueType"] = "Conference"
    elif any([keyword in venue for keyword in journal_keywords]):
        df.loc[idx, "VenueType"] = "Journal"
    else:
        df.loc[idx, "VenueType"] = "Unknown"

# '#', '对应创新点', and 'Citations' columns if not empty are int
df['#'] = df['#'].astype('Int64')
df['Citations'] = df['Citations'].astype('Int64')
df['对应创新点'] = df['对应创新点'].astype('Int64')



df.to_csv(CSV_OUT, index=False)