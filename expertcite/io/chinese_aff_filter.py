import pandas as pd
import os

CHINESE_AFFS = 'chinese|xi\'an|nankai|beihang|hanyang|alibaba|peking|state key lab|shenzhen|shanxi|shandong|wuhan|shanghai|fujian|hongkong|huazhong|changsha|taiwan|fudan|- cn|hong kong|tencent|huawei|sun yat|nanjing|zhejiang|tsinghua|ant group|beijing|china|xidian'
OUT_AFFS = ' - |ibm|japan|texas|california|washington|buffalo|oxford|carnegie|india|eth|nanyang|singapore'

def merge_and_filter_files_v1(directory, output_file):
    # 获取目录中的所有文件
    files = [f for f in os.listdir(directory) if f.endswith('.xlsx')]

    # 读取每个文件并将它们合并到一个DataFrame中
    df = pd.concat([pd.read_excel(os.path.join(directory, f)) for f in files])

    # 计算每个单位的出现次数
    counts = df['单位'].value_counts()

    # 提取单位列，去除重复的单位，并按照字母顺序排列
    units = df['单位'].drop_duplicates().sort_values()

    # 将Series转换回DataFrame
    units = units.to_frame()

    # 添加"国内"列，如果单位包含CHINESE_AFFS中的任何一个词（不区分大小写），则设置为1
    # 如果单位包含OUT_AFFS中的任何一个词（不区分大小写），则设置为0，否则设置为空
    units['国内'] = units['单位'].str.lower().apply(lambda x: -1 if pd.isna(x) else
                                                1 if any(word in x for word in CHINESE_AFFS.split('|')) else 
                                                0 if any(word in x for word in OUT_AFFS.split('|')) else -1)

    # 添加"计数"列
    units['计数'] = units['单位'].map(counts)

    # 如果"计数"为1，但单位不在CHINESE_AFFS中，那么"国内"将被设置为0
    units.loc[(units['计数'] == 1) & (units['国内'] != 1), '国内'] = 0

    # 将'国内'为0的行提前，并将这些行的'国内'值修改为空
    units.sort_values(['计数', '国内'], ascending=[False, False], inplace=True)
    units.loc[units['国内'] == -1, '国内'] = ''

    # 将"计数"列放在"国内"列前面
    units = units[['计数', '单位', '国内']]

    # 将结果保存到一个新的Excel文件中
    units.to_excel(output_file, index=False)

def merge_and_filter_files_v2(directory, output_file):
    # 获取目录中的所有文件
    files = [f for f in os.listdir(directory) if f.endswith('.xlsx')]

    # 初始化一个空的DataFrame来存储所有的数据
    all_data = pd.DataFrame()

    # 读取每个文件并将它们合并到一个DataFrame中
    for file in files:
        df = pd.read_excel(os.path.join(directory, file))
        df['文件名'] = os.path.splitext(file)[0]
        all_data = pd.concat([all_data, df])

    # 提取单位列，去除重复的单位，并按照字母顺序排列
    units = all_data['单位'].drop_duplicates().sort_values()

    # 将Series转换回DataFrame
    units = units.to_frame()

    # 添加"国内"列，如果单位包含CHINESE_AFFS中的任何一个词（不区分大小写），则设置为1
    # 如果单位包含OUT_AFFS中的任何一个词（不区分大小写），则设置为0，否则设置为空
    units['国内'] = units['单位'].str.lower().apply(lambda x: -1 if pd.isna(x) else
                                                1 if any(word in x for word in CHINESE_AFFS.split('|')) else 
                                                0 if any(word in x for word in OUT_AFFS.split('|')) else -1)

    # 计算每个单位的出现次数
    counts = all_data['单位'].value_counts()

    # 添加"计数"列
    units['计数'] = units.index.map(counts)

    # 如果"计数"为1，但单位不在CHINESE_AFFS中，那么"国内"将被设置为0
    units.loc[(units['计数'] == 1) & (units['国内'] != 1), '国内'] = 0

    # 将'国内'为0的行提前，并将这些行的'国内'值修改为空
    units.sort_values(['国内', '计数'], ascending=[False, False], inplace=True)
    units.loc[units['国内'] == -1, '国内'] = ''

    # 将"计数"列放在"国内"列前面
    units = units[['计数', '单位', '国内']]

    # 将结果保存到一个新的Excel文件中
    units.to_excel(output_file, index=False)

    # 从all_data中筛选出'国内'为1的行，并将这些行导出到一个新的Excel文件中
    domestic_entries = all_data[all_data['单位'].isin(units[units['国内'] == 1]['单位'])]
    domestic_entries.to_excel('domestic_entries.xlsx', index=False)

# 使用你的目录和输出文件名替换下面的值
# merge_and_filter_files_v2('data', 'output.xlsx')
merge_and_filter_files_v1('data', 'output.xlsx')
