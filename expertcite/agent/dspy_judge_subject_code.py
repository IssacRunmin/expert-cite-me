import os

import dspy
import pandas as pd

INPUT_XLSX = "data/浙江省奖公示/浙江省奖公示v2.xlsx"
OUTPUT_XLSX = "data/浙江省奖公示/浙江省奖公示_含学科分类.xlsx"

API_BASE = "https://dashscope.aliyuncs.com/compatible-mode/v1"
MODEL_NAME = "qwen-plus"
# API_KEY = os.getenv("DASHSCOPE_API_KEY")  # 请设置环境变量 DASHSCOPE_API_KEY
API_KEY = "sk-aaa4a33f2ee64c3d8730ef6e382c90be"


class SubjectCodeSignature(dspy.Signature):
    """
    给定的申请自然科学奖、科技进步奖等奖的成果名称和提名意见，判断并返回学科分类名称。着重分类下面信息学部相关的学科：
电子学与信息系统 F01
信息理论与信息系统 F0101
信号理论与信号处理 F0102
电路与系统 F0103
电磁场与微波技术 F0104
电子离子物理、材料与器件 F0105
生物电子学 F0106
可靠性技术理论与应用 F0107
计算机科学 F02
理论计算机科学 F0201
计算机软件 F0202
计算机系统结构 F0203
计算机外围设备技术 F0204
计算机应用基础研究 F0205
中国语言文字信息处理 F0206
自动化科学 F03
控制理论 F0301
工程系统与控制 F0302
系统科学与系统工程 F0303
模式信息处理 F0304
智能系统与知识工程 F0305
机器人学及机器人技术 F0306
半导体科学 F04
半导体材料 F0401
微电子学 F0402
半导体光电子学 F0403
半导体其它器件 F0404
半导体物理 F0405
半导体化学 F0406
半导体理化分析 F0407
光学和光电子学 F05
光学信息处理 F0501
光电子器件 F0502
光信息传输 F0503
激光 F0504
非线性光学 F0505
红外技术 F0506
光谱技术 F0507
技术光学 F0508
光学和光电子材料 F0509
交叉学科中的光学问题 F0510 
其余学科模糊分类：
数学 A01
力学 A02
天文学 A03
物理学Ⅰ A04
物理学Ⅱ A05
无机化学 B01
有机化学 B02
物理化学 B03
高分子化学 B04
分析化学 B05
化学工程及工业化学 B06
环境化学 B07
基础生物学 C01
农业科学 C02
医学与药学 C03
地理学、土壤学和遥感 D01
地质学 D02
地球化学 D03
地球物理学和空间物理学 D04
大气科学 D05
海洋科学 D06
金属材料学科 E01
有机高分子材料学科 E03
冶金与矿业学科 E04
机械工程学科 E05
工程热物理与能源利用学科 E06
电工学科 E07
建筑环境与结构工程学科 E08
水利学科 E09
农业工程 E10
林业工程 E11
食品工程 E12
纺织科学技术 E13
管理科学 G01
工商管理 G02
宏观管理与政策 G03
    """
    project_name:str = dspy.InputField(desc="成果名称")
    expert_opinion:str = dspy.InputField(desc="提名意见")
    subject_name:str = dspy.OutputField(desc="学科分类名称")

if __name__ == "__main__":
    df = pd.read_excel(INPUT_XLSX)
    if os.path.exists(OUTPUT_XLSX):
        df = pd.read_excel(OUTPUT_XLSX)
    if "学科分类" not in df.columns:
        df["学科分类"] = ""
    if "学科分类_推理过程" not in df.columns:
        df["学科分类_推理过程"] = ""
    model = dspy.LM(f'openai/{MODEL_NAME}', api_base=API_BASE, api_key=API_KEY)
    dspy.configure(lm=model)
    judger = dspy.Predict(signature=SubjectCodeSignature)
    print("Starting classification...")
    for index, row in df.iterrows():
        project_id = row["提名号"]
        project_name = row["成果名称"]
        expert_opinion = row["提名意见"]
        # if nan
        if not pd.isna(row["学科分类"]):
            print(f"Already classified, skipping...{project_id}: {row['学科分类']}")
            continue
        result = judger(project_name=project_name, expert_opinion=expert_opinion)
        subject_name = result.subject_name.strip()
        # reasoning = result.reasoning.strip()
        df.at[index, "学科分类"] = subject_name
        df.at[index, "学科分类_推理过程"] = ""
        print(f"Classified {project_name}: {subject_name}")
        df.to_excel(OUTPUT_XLSX, index=False)
