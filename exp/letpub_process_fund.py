# -*- coding: utf-8 -*-
"""letpub_process_fund.py
process xlsx file from LetPub to find the funding information

"""
import os
import re
import json
import pandas as pd

# UNIVERSITY = [
#     "杭州电子科技大学",
#     "浙江工业大学",
#     "西湖大学",
#     "之江实验室",
#     "杭州师范大学",
#     "浙江财经大学",
#     "浙江师范大学",
#     "浙江科技学院",
#     "浙江工商大学",
#     "湖州师范学院",
#     "丽水学院",
#     "浙江理工大学",
#     "宁波大学",
#     "温州大学",
#     "嘉兴学院",
# ]
UNIVERSITY = ["浙江_汇总"]
FOUND_EXCEED = 100
COLUMNS = ("是否问过", "具体", "人名", "单位", "职称/Title", 
           "优青/杰青/重点项目负责人", "年龄", "几处", "代码", 
           "研究方向", "2023年问的人")

def main(in_xlsx:str, out_xlsx:str):
    in_pd = pd.read_excel(in_xlsx)
    res_pd = pd.DataFrame(columns=COLUMNS)
    # sort using "单位" and "负责人" as key
    in_pd = in_pd.sort_values(by=["单位", "负责人"])
    # get the unique "单位" with "负责人"
    unique_pd = in_pd.drop_duplicates(subset=["单位", "负责人"])
    for index, row in unique_pd.iterrows():
        # get the funding information
        funding = in_pd[(in_pd["单位"] == row["单位"]) & (in_pd["负责人"] == row["负责人"])]
        # sum the "金额（万）" and check if exceed the FOUND_EXCEED
        found_sum = funding["金额（万）"].sum()
        if found_sum > FOUND_EXCEED:
            print(f"Found: {row['单位']} - {row['负责人']} - {found_sum}")
            # combine the funding information
            res_row = {}
            res_row["人名"] = row["负责人"]
            res_row["单位"] = row["单位"]
            # 优青/杰青/重点项目负责人 is the combine of the funding in "项目类型"
            uniq_projects = funding["项目类型"].unique()
            # drop nan
            uniq_projects = [project for project in uniq_projects if not pd.isna(project)]
            # also, drop the "面上项目" or "联合基金项目" project
            # uniq_projects = [project for project in uniq_projects if project != "面上项目" and project != "联合基金项目"]
            res_row["优青/杰青/重点项目负责人"] = "、".join(uniq_projects)
            # 代码 is the combine of the funding in "二级代码"
            uniq_codes = funding["二级代码"].unique()
            # drop nan
            uniq_codes = [code for code in uniq_codes if not pd.isna(code)]
            res_row["代码"] = ",".join(uniq_codes)
            # 研究方向 is the combine of the funding in "二级学科"
            uniq_subjects = funding["二级学科"].unique()
            # drop nan
            uniq_subjects = [subject for subject in uniq_subjects if not pd.isna(subject)]
            res_row["研究方向"] = "，".join(uniq_subjects)  
            # res_pd = pd.concat([res_pd, funding], ignore_index=True)
            res_pd = res_pd.append(res_row, ignore_index=True)

    res_pd.to_excel(out_xlsx, index=False)

if __name__ == "__main__":
    main("data/letpub/浙江_汇总.xls", "data/letpub/浙江_汇总_筛选.xlsx")
    
