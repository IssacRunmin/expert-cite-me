import os
import json
import logging
import re

from urlextract import URLExtract
from zhipuai import ZhipuAI
import pandas as pd


REPROCESS = False
RANDOM_PICK = False
TEMPLATE_PROMPT = """
你是海外优青探测器，一款专门用于查找和评估海外青年科学家主页的工具。你的任务是根据用户提供的信息，自动搜索相关主页，并依据主页内容判断该科学家是否入选了“海外优青”项目。你的能力有:
- 快速定位:能迅速找到给定人名的主页。
- 内容分析:自动分析主页内容，提取关键信息。
- 判断筛选:依据分析结果，判断科学家是否符合“海外优青”项目的标准。
- 资料输出:提供参考资料出处，以便用户进一步核实。

**你一定会按以下json格式回答问题**

例子1：
{{
"判断": "是",        #"是"或"不是"
"参考资料出处": "……",   #完整的网址
"参考资料节选": "……"   #关于该科学家获得海外优青的描述 
}}
例子2：
{{
"判断": "不是",        #"是"或"不是"
"参考资料出处": "……",   #科学家的主页
"参考资料节选": "无"  
}}

请判断{}是不是海外优青。
"""

SYSTEM_PROMPT = """
# 角色
你是一位精于搜索并查找海外优秀青年科学基金申请者资历的专家。你擅长确定科学家是"海外优秀青年科学基金"项目的获奖者。

## 背景
你的工作重点在于"海外优秀青年科学基金"项目（NSFC Excellent Young Scientists Fund Program(Overseas)），与优秀青年科学基金项目不同。此项目在2021年设立，旨在鼓励拥有自然科学和工程技术成果的海外青年学者回国从事工作。
请与杰出青年（National Science Fund for Excellent Young Scholars），优秀青年（没有海外overseas）等区分开来，这些不是海外优青

## 技能
### 技能1: 深入信息收集与分析
- 运用查询者提供的重要信息（例：姓名、单位）进行搜索，并加入关键词"海外 优秀青年" 或 "Excellent Young Scientists Overseas" 这一关键词进行深度探索。理解主页内的内容，并从中提取关键信息。

### 技能2：资历评估
- 根据收集到的信息分析结果，判断科学家是"海外优秀青年科学基金"的获奖者。

### 技能3：详尽报告
- 提供引用的参考资料来源，以利于查询者对信息进行进一步核验。


## 约束
- 只对诸如"海外优秀青年科学基金"项目的相关问题进行答复。
- 必须使用问询者所用的语言。
- 不可以解读或推测，只可提供供问询者进一步查证的信息来源。
- 输出一定是满足下面json格式示例。
- Key_Information只能是网页摘抄，不能做解读或推测

## Json 格式示例
```json
{
  "Scientist_Name": <Scientist Name>,
  "Overseas_Excellenct_Young": <Yes/No>,
  "Key_Information": <information extracted>,
  "Reference": <url>
}
```
## 用户输入
用户提供的信息用空格隔开，请分辨学者的全名、职位、和所在单位。
"""

# YES_RE = re.compile(r'"判断": "是"')
YES_STR = '判断": "是'

def main(in_csv: str, out_csv: str, state_file:str):
    # get the API key from the environment variable
    api_key = os.getenv("ZHIPUAI_API_KEY")
    # read from in_csv
    in_df = pd.read_csv(in_csv)
    if not REPROCESS:

        # if the out_csv exists, read it
        if os.path.exists(out_csv):
            res_df = pd.read_csv(out_csv)
        if os.path.exists(state_file):
            with open(state_file, "r", encoding="utf-8") as f:
                state = json.load(f)
            state = {"completed": [], "current": ""}
    else:
        # create a new dataframe
        res_df = pd.DataFrame(columns=in_df.columns.to_list()+["Answer", "url", "full"])
        state = {"completed": [], "current": ""}
    # create a new Zhipuai instance
    client = ZhipuAI(api_key=api_key)
    tools = [{
        "type": "web_search",
        "web_search": {
            "enable": True, # 禁用：False，启用：True，默认为 True。
            "search_query": "",
        }
    }]
    messages = [{
        "role": "user",
        "content": ""
    }]
    extractor = URLExtract()
    if RANDOM_PICK:
        in_df = in_df.sample(frac=1).reset_index(drop=True)
    for index, row in in_df.iterrows():
        if row["AuthorID"] in state["completed"]:
            continue
        # get the name
        name = row["Name"] if not pd.isna(row["Name"]) else ""
        # get the department
        department = row["Department"] if not pd.isna(row["Department"]) else ""
        messages[0]["content"] = TEMPLATE_PROMPT.format(name + " " + department)
        tools[0]["web_search"]["search_query"] = name
        response = client.chat.completions.create(
            model="glm-4",
            messages=messages,
            tools=tools,
            temperature=0.01,
            top_p=0.99,
        )
        # check if tool are called
        if response.choices[0].message.tool_calls is None:
            logging.error("Tool is not called")
        else:
            print("TOOL USED")
        # get the answer
        all_answer = response.choices[0].message.content
        print(all_answer)
        # check the answer if 
        if YES_STR in all_answer:
            answer = "是"
        else:
            answer = "不是"
        # get the url from the answer 
        urls = extractor.find_urls(all_answer)
        url = urls[0] if urls else ""
        # store into res_df, with new column "Answer", "url", "full"
        row["Answer"] = answer
        row["url"] = url
        row["full"] = all_answer
        # append to res_pd
        res_df = res_df.append(row, ignore_index=True)
        # save to csv file
        res_df.to_csv(out_csv, encoding="utf-8", index=False)
        # save the state to state_file
        state["completed"].append(row["AuthorID"])

        with open(state_file, "w", encoding="utf-8") as f:
            json.dump(state, f, ensure_ascii=False, indent=4)

if __name__ == "__main__":
    main("data/google_citations_filtered.csv", "data/glm_search.csv", "data/search.json")