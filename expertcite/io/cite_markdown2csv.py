'''
Description: Process the markdown file from http://naas.nju.edu.cn/cite to 
    get the paper and its fellow authors. 
'''
import re
import csv
import json
from collections import defaultdict
from typing import List, Dict, Any

FELLOW_PATTERN = re.compile(r"^####\s+(.+)$", re.MULTILINE)
AUTHOR_PATTERN = re.compile(r"^\d+\.\s+(.+)$", re.MULTILINE)
PAPER_PATTERN = re.compile(r"- \[(.*? '\d{2} .*?)\] ([^\[]*) ((?:\[#\d+\]\(.*?\)\s*)+)")
YEAR_PATTERN = re.compile(r".* '(\d{2}) .*")
CITATION_PATTERN = re.compile(r"\[#(\d+)\]")

BUG_PAPERS = [
    "Jamming aware routing for MHWN with dynamic measurement"
]
FILTER_AUTHORS = [
    "Wenyuan Xu"
]

def main(file_path:str):
    current_fellow = ""
    current_author = ""
    papers:Dict[str, Dict[str, Any]] = defaultdict(lambda: {
        "Scholars": defaultdict(list),  # name -> [fellowships]
        "Publication": "",
        "Year": "",
        "Citations": set()})
    with open(file_path, "r", encoding="utf-8") as f:
        lines = f.readlines()
    for line in lines:
        line = line.strip()
        fellow_match = FELLOW_PATTERN.match(line)
        if fellow_match:
            current_fellow = fellow_match.group(1)
            continue
        author_match = AUTHOR_PATTERN.match(line)
        if author_match:
            current_author = author_match.group(1)
            continue
        paper_match = PAPER_PATTERN.match(line)
        if paper_match:
            publication = paper_match.group(1)
            year = "20" + YEAR_PATTERN.match(publication).group(1)
            title = paper_match.group(2)
            if title.endswith('.'):
                title = title[:-1]
            if title in BUG_PAPERS:
                continue
            citations = CITATION_PATTERN.findall(paper_match.group(3))
            papers[title]["Publication"] = publication
            papers[title]["Year"] = year
            papers[title]["Citations"].update(citations)
            authors = papers[title]["Scholars"]
            authors[current_author].append(current_fellow)
            ...
    filename = file_path.split(".")[0]
    # filter authors, if authors in FILTER_AUTHORS, remove the entire paper
    for paper in list(papers.keys()):
        authors = papers[paper]["Scholars"]
        if any(author in FILTER_AUTHORS for author in authors):
            del papers[paper]
    author_lens = [len(item["Scholars"]) for item in papers.values()]
    max_author_len = max(author_lens)
    with open(f"{filename}.csv", "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        author_fellowship_header = []
        for i in range(max_author_len):
            author_fellowship_header.append(f"Scholar{i+1}")
            author_fellowship_header.append(f"Fellowship{i+1}")
        header = ["ID", "Title", "Publication", "Year", "Citations"] + author_fellowship_header
        writer.writerow(header)
        idx = 1
        for title, items in papers.items():
            row = [idx, title, items["Publication"], items["Year"], ", ".join(items["Citations"])]
            idx += 1
            authors = items["Scholars"]
            for author, fellowships in authors.items():
                row.append(author)
                row.append(", ".join(fellowships))
            for _ in range(max_author_len - len(authors)):
                row.append("")
                row.append("")
            writer.writerow(row)
    output_json = []
    for idx, paper in enumerate(papers):
        res = {"ID": idx+1, "Title": paper}
        item = papers[paper]
        item["Citations"] = [int(item) for item in item["Citations"]]
        res.update(item)
        output_json.append(res)
    with open(f"{filename}.json", "w", encoding="utf-8") as f:
        json.dump(output_json, f, ensure_ascii=False) # indent=4
    with open(f"{filename}.jsonl", "w", encoding="utf-8") as f:
        for item in output_json:
            f.write(json.dumps(item, ensure_ascii=False) + "\n")
    # papers_recent = {paper: items for paper, items in papers.items() if int(items["Year"]) >= 2019}
    output_recent = [item for item in output_json if int(item["Year"]) >= 2019]
    with open(f"{filename}_recent.jsonl", "w", encoding="utf-8") as f:
        # for paper, items in papers_recent.items():
        #     f.write(json.dumps({paper: items}, ensure_ascii=False) + "\n")
        for item in output_recent:
            f.write(json.dumps(item, ensure_ascii=False) + "\n")

if __name__ == "__main__":
    main("data/Cites_WenyuanXu.md")