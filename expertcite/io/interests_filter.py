# -*- coding: utf-8 -*-
"""
Offline filter for Google Scholar citations
Need to optimize, currently O(n^2)

"""

__author__ = "Runmin Ou"

import os
import json

import pandas as pd

DEPARTMENT_OUT = ("Chemistry", "Life", "Chemical", "PhD", "Materials", "Physics", 
                  "Health", "Biomedical", "Hydraulic", "Environment", "Political",
                  "Nuclear", "Aerosapce", "Ph.D", "Student", "PhD", "Ph.D.", "Candidate")

INTERESTS_OUT = ("Fluid", "Metal", )

INTERESTS_IN = ("Machine Learning", "Deep Learning", "Computer Vision", "Natural Language Processing",
                "Wireless Communications", "Signal Processing", "Information Theory", "Coding Theory",
                "Reinforcement Learning", "Graph Neural Networks", "Knowledge Graph", "Data Mining",
                "Information Retrieval", "Computer Graphics", "Computer Simulation",
                "Artificial Intelligence", "Robotics", "Human-Computer Interaction", "Computer Networks",
                "Big Data", "Cloud Computing", "Edge Computing", "Fog Computing", "Internet of Things",
                "Blockchain", "Cybersecurity", "Quantum Computing", "Quantum Communication",
                "LLMs", "transfer learning", "Parallel computing", "Distributed computing", "High-performance computing",
                "Computational Imaging", "network security")

CITATION_RANGE = (100, 100000)

# tansfer into litter case
DEPARTMENT_OUT = [d.lower() for d in DEPARTMENT_OUT]
INTERESTS_OUT = [i.lower() for i in INTERESTS_OUT]
INTERESTS_IN = [i.lower() for i in INTERESTS_IN]
COLUMNS = ("Orgnization", "Name", "Department", "Citations", "Interests", "AuthorID")
REPROCESS = True

def filter_citations(in_csv: str, out_csv: str, pending_csv: str) -> dict:
    """
    filter citations by department and interests
    :param in_csv: input csv file
    :param out_csv: output csv file
    :return: match of department and interests
    """
    # create counter for department and interests
    res_match = {"department_out": {d: 0 for d in DEPARTMENT_OUT},
                 "interests_out": {i: 0 for i in INTERESTS_OUT},
                 "interests_in": {i: 0 for i in INTERESTS_IN}}
    res_df = pd.read_csv(in_csv)
    if os.path.exists("data/match.json") and not REPROCESS:
        with open("data/match.json", "r", encoding="utf-8") as f:
            res_match = json.load(f)
    if os.path.exists(out_csv) and not REPROCESS:   
        out_df = pd.read_csv(out_csv)
    else:
        out_df = pd.DataFrame(columns=COLUMNS)  # create a new dataframe   
        # remove the department_out and interests_out from res_df
        for d in DEPARTMENT_OUT:
            res_df = res_df[~res_df["Department"].fillna("").str.contains(d, case=False)]
        # 1. get the interests_in:
        for i in INTERESTS_IN:
            for index, row in res_df.iterrows():
                if pd.isna(row["Citations"]):
                    continue
                if CITATION_RANGE[0] <= row["Citations"] <= CITATION_RANGE[1]:
                    if not pd.isna(row["Interests"]) and i in row["Interests"].lower():
                        # also check if the row is already in out_df
                        if row["AuthorID"] not in out_df["AuthorID"].values:
                            out_df = out_df.append(row, ignore_index=True)
                        # out_df = pd.concat([out_df, row], ignore_index=True)
                        res_match["interests_in"][i] += 1
        # calculate the total number of interests_in
        total_interests_in = sum(res_match["interests_in"].values())
        print("Total number of interests_in: ", total_interests_in)
        # uniq the out_df
        out_df = out_df.drop_duplicates(subset=["AuthorID"])
        print("Total number of interests_in after uniq: ", out_df.shape[0])
        # save res_match to "data/match.json"
        with open("data/match.json", "w", encoding="utf-8") as f:
            json.dump(res_match, f, ensure_ascii=False, indent=4)
        # sort the out_df by Citations from more to less
        out_df = out_df.sort_values(by="Citations", ascending=False)
        out_df.to_csv(out_csv, encoding="utf-8", index=False)
    # remove the interests_in from res_df
    for i in INTERESTS_IN:
        res_df = res_df[~res_df["Interests"].fillna("").str.contains(i)]
    # 2. get the department_out and interests_out
    for index, row in res_df.iterrows():
        # department = row["Department"].lower() if not pd.isna(row["Department"]) else ""
        interests = row["Interests"].lower() if not pd.isna(row["Interests"]) else ""
        # check if department is in department_out
        # for d in DEPARTMENT_OUT:
        #     if d in department:
        #         res_match["department_out"][d] += 1
        #         break
        # check if interests is in interests_out
        for i in INTERESTS_OUT:
            if i in interests:
                res_match["interests_out"][i] += 1
                # break
    # calculate the total number of department_out
    # total_department_out = sum(res_match["department_out"].values())
    # print("Total number of department_out: ", total_department_out)
    # calculate the total number of interests_out
    total_interests_out = sum(res_match["interests_out"].values())
    print("Total number of interests_out: ", total_interests_out)
    # save res_match to "data/match.json"
    with open("data/match.json", "w", encoding="utf-8") as f:
        json.dump(res_match, f, ensure_ascii=False, indent=4)
    
    for i in INTERESTS_OUT:
        res_df = res_df[~res_df["Interests"].fillna("").str.contains(i)]
    # 3. save the filtered citations to pending_csv
    res_df.to_csv(pending_csv, encoding="utf-8", index=False)
    

if __name__ == "__main__":
    filter_citations("data/google_citations.csv", "data/google_citations_filtered.csv", "data/google_citations_pending.csv")
    print("Filtered citations saved to data/citations_filtered.csv")