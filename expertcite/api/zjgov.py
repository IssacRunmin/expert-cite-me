import os
import json
import base64
import urllib.parse

import requests
import pandas as pd
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad, unpad
from pandas import DataFrame

### COOKIES 需要自己抓包获取
cookies = {
    "JSESSIONID": "D465FA79123C96EC1D2818474077A439",
    "SESSION": "e4a71184-b8a2-4ec4-8114-3862e09057dc"
}

REPROCESS = True  # 是否重新抓取已存在的文件
OUTPUT_FILE = "awards.xlsx"

# 控制台 console.log(topcheer.Encrypt.toString()) 可见 KEY 和 IV
KEY = b"hh1de0w2ou1ee0e9"
IV = b"6u7hxlh59qsg457k"
TYPE = {
    "自然科学奖":    "NjfURy4g9RK6wl%252FnKpyfkg%253D%253D",
    "科学技术进步奖": "hECUeKRMqgUa0lIF7v1dWQ%253D%253D",
    "技术发明奖":    "pGYV2E6IKlWsg9LNPNfW7g%253D%253D",
}
BASE_INFO_MAP = { # in json: "data" -> "baselist" -> [0]
    "recommendnumber": "提名号",
    "prijectbasename": "成果名称",
    "jllb": "提名奖项",
    "tjjldj": "提名等级",
    "yearflag": "年度",
    "tdcy": "主要成员姓名",
    "tjlx": "推荐类型",
    "enterpriseall": "完成单位",
    "recommendname": "提名单位",
    "recommendsuggestion": "提名意见",
}
WCR_MAP = { # in json: "data" -> "wcrlist" -> [0]
    "name": "第一完成人姓名",
    "technicaltitle": "技术职称",
    "workplace": "工作单位",
}
ZJ_MAP = { # in json: "data" -> "zjlist" -> [0]
    "name": "提名专家",

    "title": "专家职称",
    "workplace": "专家单位",
    "major": "专家专业",
    "shyj": "提名意见",
}
# WCDW_MAP = { # in json: "data" -> "wcdwlist" -> [0]
#     "organizationname": "单位名称",
# }
COLUMN_ORDER = [
    "奖项类型", "提名号", "提名奖项", "提名等级", "成果名称", "年度", 
    "第一完成人姓名", "技术职称", "工作单位", 
    "推荐类型", "提名单位", "提名专家", "提名意见", "专家职称", "专家单位", "专家专业",
    "主要成员姓名", "完成单位"
]
LIST_URL = "https://pm.kjt.zj.gov.cn/PmsAward/findAwardGsclist.do?type={type}"
ITEM_URL = "https://pm.kjt.zj.gov.cn/PmsAward/findAwardGscontent.do?sourceid={sourceid}"
OUTPUT_DIR = "data/浙江省奖公示"


def topcheer_decrypt(b64_cipher: str) -> str:
    """仿 topcheer.Decrypt() 实现"""
    cipher = AES.new(KEY, AES.MODE_CBC, IV)
    decrypted = cipher.decrypt(base64.b64decode(b64_cipher))
    try:
        return unpad(decrypted, AES.block_size).decode('utf-8')
    except:
        return decrypted.decode('utf-8', errors='ignore')

def topcheer_encrypt(word: str) -> str:
    cipher = AES.new(KEY, AES.MODE_CBC, IV)
    padded = pad(word.encode('utf-8'), AES.block_size)
    encrypted = cipher.encrypt(padded)
    # JS 中返回的是 Base64(ciphertext)
    return base64.b64encode(encrypted).decode('utf-8')

def double_encode(s: str) -> str:
    return urllib.parse.quote(urllib.parse.quote(s))

headers = {
    "User-Agent": "Mozilla/5.0 ...",
    "Content-Type": "application/json;charset=UTF-8",
    "Origin": "https://pm.kjt.zj.gov.cn",
    "Referer": "https://pm.kjt.zj.gov.cn/lib/achievementoffice/kjjgs.html",
}

def fetch_award(sourceid: str):
    quoted_sourceid = double_encode(topcheer_encrypt(sourceid))
    url = f"https://pm.kjt.zj.gov.cn/PmsAward/findAwardGscontent.do?sourceid={quoted_sourceid}"
    data = {"gsstate": topcheer_encrypt("slgs")}
    r = requests.post(url, json=data, headers=headers, cookies=cookies)
    return decrypt_award_data(r.json())

def decrypt_award_data(encrypted_data: dict):
    """递归解密结构中所有疑似 Base64 AES 字符串"""
    if isinstance(encrypted_data, dict):
        return {k: decrypt_award_data(v) for k, v in encrypted_data.items()}
    elif isinstance(encrypted_data, list):
        return [decrypt_award_data(v) for v in encrypted_data]
    elif isinstance(encrypted_data, str):
        # 判断是否可能是 Base64 字符串
        if len(encrypted_data) % 4 == 0 and all(c.isalnum() or c in '+/=' for c in encrypted_data):
            try:
                dec = topcheer_decrypt(encrypted_data)
                return dec
            except Exception as e:
                print(f"解密失败: {encrypted_data}")
                return encrypted_data
        else:
            return encrypted_data
    else:
        return encrypted_data

def save_jsons():
    if not os.path.exists(OUTPUT_DIR):
        os.makedirs(OUTPUT_DIR)
    for award_type, type_code in TYPE.items():
        award_list_json_path = os.path.join(OUTPUT_DIR, f"{award_type}.json")
        if os.path.exists(award_list_json_path) and not REPROCESS:
            with open(award_list_json_path, "r", encoding="utf-8") as f:
                award_list = json.load(f)
        else:
            url = LIST_URL.format(type=type_code)
            data = {"filter": ""}
            print(f"Fetching award list for {award_type}...")
            r = requests.post(url, json=data, headers=headers, cookies=cookies)
            award_list = decrypt_award_data(r.json())
            with open(award_list_json_path, "w", encoding="utf-8") as f:
                json.dump(award_list, f, ensure_ascii=False, indent=2)
    
        print(f"Found {len(award_list)} awards for {award_type}.")
        
        for award in award_list["data"]:
            sourceid = award.get("sourceid")
            recommendnumber = award.get("recommendnumber")
            if not sourceid:
                continue
            json_dir = os.path.join(OUTPUT_DIR, award_type)
            if not os.path.exists(json_dir):
                os.makedirs(json_dir)
            json_path = os.path.join(json_dir, f"{recommendnumber}.json")
            if not os.path.exists(json_path) or REPROCESS:
                print(f"Fetching details for award {recommendnumber}...")
                award_details = fetch_award(sourceid)
                with open(json_path, "w", encoding="utf-8") as f:
                    json.dump(award_details, f, ensure_ascii=False, indent=2)
                print(f"Saved details to {json_path}.")

if __name__ == "__main__":
    # save_jsons()
    # try to read output file
    output_path = os.path.join(OUTPUT_DIR, OUTPUT_FILE)
    all_dfs = []
    for award_type in TYPE.keys():
        json_dir = os.path.join(OUTPUT_DIR, award_type)
        if not os.path.exists(json_dir):
            continue
        for filename in os.listdir(json_dir):
            if not filename.endswith(".json"):
                continue
            json_path = os.path.join(json_dir, filename)
            with open(json_path, "r", encoding="utf-8") as f:
                award_data = json.load(f)
            base_info = award_data.get("data", {}).get("baselist", [{}])[0]
            wcr_list = award_data.get("data", {}).get("wcrlist", [])
            zj_list = award_data.get("data", {}).get("zjlist", [])
            # wcdw_list = award_data.get("data", {}).get("wcdwlist", [])
            
            base_info_extracted = {v: base_info.get(k, "") for k, v in BASE_INFO_MAP.items()}
            base_info_extracted["奖项类型"] = award_type
            all_info = base_info_extracted.copy()
            if wcr_list:
                first_wcr = wcr_list[0]
                wcr_extracted = {v: first_wcr.get(k, "") for k, v in WCR_MAP.items()}
                all_info.update(wcr_extracted)

            if zj_list:
                first_zj = zj_list[0]
                zj_extracted = {v: first_zj.get(k, "") for k, v in ZJ_MAP.items()}
                all_info.update(zj_extracted)
            all_dfs.append(DataFrame([all_info]))


    if all_dfs:
        # final_df = pd.concat(all_dfs, ignore_index=True)
        # final_df.to_excel(output_path, index=False)
        # print(f"Saved all data to {output_path}.")
        final_df = pd.concat(all_dfs, ignore_index=True)
        final_df = final_df.reindex(columns=COLUMN_ORDER)
        final_df.to_excel(output_path, index=False)
        print(f"Saved all data to {output_path}.")