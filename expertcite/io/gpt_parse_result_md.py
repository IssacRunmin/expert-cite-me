import pandas as pd


def read_markdown(file_path):
    with open(file_path, 'r', encoding='utf-8') as file:
        markdown_list = file.readlines()
    return markdown_list


def process_markdown(markdown_list):
    data = []
    for line_no, item in enumerate(markdown_list):
        if item.startswith('   -') or item.startswith('    -') or item.startswith('     -'):  # 跳过打分项
            continue
        elif item != '\n':
            title = item.split('.')[1].strip()  # 获取标题
            score_lis = [int(markdown_list[line_no+i].split(': ')[-1])
                         for i in range(1, 6)]
            # print(score_lis)
            data.append((title, score_lis))
    return data


def update_excel(excel_file_path, data):
    excel_data = pd.read_excel(excel_file_path, engine='openpyxl')
    for title, score_lis in data:
        row_index = excel_data[excel_data['标题'] == title].index
        column_name=["Operating System Security", "Network Security",
            "AI Security",	"Hardware Security", "Other"]
        
        if not row_index.empty:
            for key, value in zip(column_name,score_lis):
                excel_data.at[row_index[0], key] = value
    return excel_data


def save_excel(excel_data, output_file_path):
    excel_data.to_excel(output_file_path, index=False)


def main(markdown_file_path, excel_file_path, output_file_path):
    markdown_list = read_markdown(markdown_file_path)
    data = process_markdown(markdown_list)
    excel_data = update_excel(excel_file_path, data)
    save_excel(excel_data, output_file_path)


if __name__ == "__main__":
    import os
    import glob

    # def list_md_files():
    #     # 获取当前目录下所有的.md文件
    #     md_files = glob.glob('data/all_paper.md')
        
    #     # 打印文件列表
    #     return md_files

    # # 调用函数
    # md_files = list_md_files()
    # for md_file in md_files:
    #     main(md_file, 'domestic_entries.xlsx', 'domestic_entries_out.xlsx')

    # process all_paper.md into Dataframe and save it to domestic_entries_gpt.xlsx
    data = process_markdown(read_markdown('data/all_paper.md'))
    # data is like: [str, [int, int, int, int, int]]
    res = pd.DataFrame(columns=["Title", "Operating System Security", "Network Security",
            "AI Security",	"Hardware Security", "Other Security"])
    # insert data into res without index
    out_data = []
    for d in data:
        # out_data.append()
        res = res.append(pd.Series([d[0], d[1][0], d[1][1], d[1][2], d[1][3], d[1][4]], index=res.columns), ignore_index=True)
    
    res.to_excel('domestic_entries_gpt.xlsx')