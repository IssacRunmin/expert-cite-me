from scholarly import scholarly, ProxyGenerator
import pandas as pd
import time

pg = ProxyGenerator()
# success = pg.FreeProxies()
success = pg.SingleProxy(http = "http://127.0.0.1:6152", https = "http://127.0.0.1:6152")
# scholarly.use_proxy(pg)
scholarly.use_proxy(pg, pg)
print(success)


def fetch_scholar_papers(scholar_name, start_year, end_year):
    """根据学者名字爬取指定年份范围内的论文"""
    search_query = scholarly.search_author(scholar_name)
    author = next(search_query)  # 获取第一个匹配的学者
    author_info = scholarly.fill(author)  # 获取学者的详细信息

    time.sleep(5)
    
    # 获取学者的所有论文
    papers = []
    print(f"\n正在处理学者：{scholar_name} 的论文列表...\n")
    for pub in author_info.get('publications', []):
        pub_info = scholarly.fill(pub)

        time.sleep(5)

        pub_year = int(pub_info.get('bib', {}).get('pub_year', 0))
        pub_title = pub_info.get('bib', {}).get('title', 'N/A')
        
        # 打印当前处理的论文标题和年份
        print(f"正在处理论文：{pub_title} (发表年份：{pub_year})")
        
        # 判断是否在指定年份范围内
        if start_year <= pub_year <= end_year:
            print(f"  -> 该论文符合年份范围 ({start_year}-{end_year})，添加到列表")
            paper = {
                'Title': pub_title,
                'Year': pub_year,
                'Citations': pub_info.get('num_citations', 0)
            }
            papers.append(paper)
        else:
            print(f"  -> 该论文不在年份范围 ({start_year}-{end_year}) 内，跳过")
    
    return papers

def fetch_citing_papers(paper_title):
    """根据论文标题爬取引用该论文的所有文章的信息"""
    search_query = scholarly.search_pubs(paper_title)
    citing_papers = []

    time.sleep(5)

    try:
        paper = next(search_query)  # 获取第一篇匹配的论文
        citing_paper_info = scholarly.fill(paper)  # 获取论文的详细信息
        
        time.sleep(5)

        # 获取引用该论文的所有文章
        citedby = scholarly.citedby(paper)
        
        time.sleep(5)

        for citing_paper in citedby:
            citing_info = scholarly.fill(citing_paper)
            citing_title = citing_info.get('bib', {}).get('title', 'N/A')
            journal_conference = citing_info.get('bib', {}).get('journal', 'N/A') or citing_info.get('bib', {}).get('conference', 'N/A')
            authors = citing_info.get('bib', {}).get('author', 'N/A')
            citing_year = citing_info.get('bib', {}).get('pub_year', 'N/A')
            
            citing_papers.append({
                'Citing Title': citing_title,
                'Journal/Conference': journal_conference,
                'Citing Year': citing_year,
                'Citing Authors': authors
            })

            # 打印当前处理的论文标题和年份
            print(f"找到引文：{citing_title} (发表年份：{citing_year})")
            time.sleep(5)

        return citing_papers

    except StopIteration:
        return []

def save_to_csv(scholar_name, papers):
    """将结果保存为CSV文件"""
    all_data = []
    
    for paper in papers:
        paper_title = paper['Title']
        paper_year = paper['Year']
        citations = paper['Citations']
        
        # 打印当前处理的论文标题、发表年份和找到的引文数量
        print(f"\n正在处理论文：{paper_title} (发表年份：{paper_year})")
        print(f"找到的引文数量：{citations}")
        
        # 获取引用该论文的文章信息
        citing_papers = fetch_citing_papers(paper_title)
        
        if citing_papers:
            for citing_paper in citing_papers:
                all_data.append({
                    'Scholar Name': scholar_name,
                    'Paper Title': paper_title,
                    'Paper Year': paper_year,
                    'Citations': citations,
                    'Citing Title': citing_paper['Citing Title'],
                    'Journal/Conference': citing_paper['Journal/Conference'],
                    'Citing Year': citing_paper['Citing Year'],
                    'Citing Authors': citing_paper['Citing Authors']
                })
        else:
            # 如果没有引用的文章，也要记录
            all_data.append({
                'Scholar Name': scholar_name,
                'Paper Title': paper_title,
                'Paper Year': paper_year,
                'Citations': citations,
                'Citing Title': 'N/A',
                'Journal/Conference': 'N/A',
                'Citing Year': 'N/A',
                'Citing Authors': 'N/A'
            })

        # 延迟，避免频繁请求被封禁
        time.sleep(5)
    
    # 保存为CSV
    df = pd.DataFrame(all_data)
    df.to_csv(f"{scholar_name.replace(' ', '_')}_papers_and_citations.csv", index=False)
    print(f"已保存数据至 {scholar_name.replace(' ', '_')}_papers_and_citations.csv")

def main():
    scholar_name = input("请输入学者姓名：")
    start_year = int(input("请输入起始年份："))
    end_year = int(input("请输入结束年份："))
    
    papers = fetch_scholar_papers(scholar_name, start_year, end_year)
    save_to_csv(scholar_name, papers)

if __name__ == "__main__":
    main()