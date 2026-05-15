'''
Description: Read honor/citation CSV, group by "My Cited Paper", call search_scholar
    per cited paper, write jsonl. Each line is a PaperInfo with nested `citations`
    (list of PaperInfo) built from honor rows; nested IDs come from data/YanjiaoChen.csv
    by matching My Cited Paper Title to that table's Title column.
'''
import argparse
import csv
import json
import os
import time
from collections import defaultdict
from typing import Any, Dict, List, Optional, Tuple

from scholarly import MaxTriesExceededException

from expertcite.scholar.common import PaperInfo
from expertcite.scholar.search import USE_PROXY, search_scholar, set_proxy

# PARENT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_HONOR_CSV = os.path.join("data", "YanjiaoChen_citations_honor.csv")
DEFAULT_PAPER_CSV = os.path.join("data", "YanjiaoChen.csv")

# Honor CSV columns (headers matched after strip)
ROW_FIELD_NAMES = (
    "Honor/Category",
    "Citing Author",
    "Citing Author Affiliation",
    "Citing Paper Info",
    "My Cited Paper Title",
    "My Cited Paper Venue",
    "My Cited Paper Year",
)


def _norm_title(s: str) -> str:
    return " ".join((s or "").strip().split())


def _pick_col(fieldnames: List[str], options: Tuple[str, ...]) -> Optional[str]:
    for h in fieldnames:
        if h is None:
            continue
        hs = h.strip().lower()
        for opt in options:
            if hs == opt.lower():
                return h
    return None


def load_title_to_id(paper_csv_path: str) -> Dict[str, int]:
    """
    Build map: normalized My Cited Paper Title -> integer ID from YanjiaoChen.csv.
    Expects columns like ID + Title (see _pick_col).
    """
    title_to_id: Dict[str, int] = {}
    with open(paper_csv_path, "r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if not reader.fieldnames:
            raise ValueError(f"No header row: {paper_csv_path}")
        id_col = _pick_col(list(reader.fieldnames), ("ID", "id", "Id", "Index", "#"))
        title_col = _pick_col(
            list(reader.fieldnames),
            ("Title", "Paper Title", "My Cited Paper Title", "PaperTitle"),
        )
        if not id_col or not title_col:
            raise ValueError(
                f"{paper_csv_path}: need an ID column and a Title column; "
                f"got {reader.fieldnames!r}"
            )
        for row in reader:
            raw_id = (row.get(id_col) or "").strip()
            title = (row.get(title_col) or "").strip()
            if not title or not raw_id:
                continue
            try:
                pid = int(float(raw_id))
            except ValueError:
                continue
            title_to_id[_norm_title(title).lower()] = pid
    return title_to_id


def _strip_row(row: Dict[str, Any]) -> Dict[str, str]:
    out: Dict[str, str] = {}
    for k, v in row.items():
        if k is None:
            continue
        key = k.strip()
        if v is None:
            out[key] = ""
        else:
            out[key] = str(v).strip()
    return out


def _citing_record(stripped: Dict[str, str]) -> Dict[str, str]:
    return {name: stripped.get(name, "") for name in ROW_FIELD_NAMES}


def _group_key(stripped: Dict[str, str]) -> Tuple[str, str, str]:
    return (
        stripped.get("My Cited Paper Title", ""),
        stripped.get("My Cited Paper Venue", ""),
        stripped.get("My Cited Paper Year", ""),
    )


def _record_resume_key(rec: Dict[str, Any]) -> Tuple[str, str, str]:
    return (
        str(rec.get("Title", "")).strip(),
        str(rec.get("Publication", "")).strip(),
        str(rec.get("Year", "")).strip(),
    )


def read_groups(csv_path: str) -> Dict[Tuple[str, str, str], List[Dict[str, str]]]:
    groups: Dict[Tuple[str, str, str], List[Dict[str, str]]] = defaultdict(list)
    with open(csv_path, "r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames:
            headers = {(h or "").strip() for h in reader.fieldnames if h is not None}
            missing = [n for n in ROW_FIELD_NAMES if n not in headers]
            if missing:
                raise ValueError(
                    f"CSV missing columns {missing}. Found: {reader.fieldnames}"
                )
        for raw in reader:
            stripped = _strip_row(raw)
            title = stripped.get("My Cited Paper Title", "")
            if not title:
                continue
            groups[_group_key(stripped)].append(_citing_record(stripped))
    return groups


def build_citing_paperinfo(
    row: Dict[str, str],
    my_cited_title: str,
    title_to_id: Dict[str, int],
) -> PaperInfo:
    """One honor CSV row -> one PaperInfo; ID from YanjiaoChen.csv via My Cited Paper Title."""
    key = _norm_title(my_cited_title).lower()
    pid = title_to_id.get(key, 0)
    citing_title = row.get("Citing Paper Info", "") or ""
    author = (row.get("Citing Author", "") or "").strip() or "Citing Author"
    honor = (row.get("Honor/Category", "") or "").strip()
    affil = (row.get("Citing Author Affiliation", "") or "").strip()
    abstract = " ".join(x for x in (affil, citing_title) if x).strip()

    scholars: Dict[str, List[str]] = {author: [honor]} if honor else {author: []}

    return PaperInfo(
        {
            "ID": pid,
            "Title": citing_title,
            "Year": row.get("My Cited Paper Year", "") or "",
            "Scholars": scholars,
            "Publication": "",
            "Citations": [],
            "CitedPapers": [],
            "Authors": author,
            "AuthorIDs": [],
            "Abstract": abstract,
            "URL": "",
            "PDF": "",
            "ScholarCitationCount": 0,
        }
    )


def build_paper_info(paper_id: int, title: str, venue: str, year: str) -> PaperInfo:
    return PaperInfo(
        {
            "ID": paper_id,
            "Title": title,
            "Year": year or "",
            "Scholars": {},
            "Publication": venue or "",
            "Citations": [],
            "CitedPapers": [],
            "Authors": "",
            "AuthorIDs": [],
            "Abstract": "",
            "URL": "",
            "PDF": "",
            "ScholarCitationCount": 0,
        }
    )


def paperinfo_to_json_dict(p: PaperInfo) -> dict:
    """JSON-serializable dict; nested citing list under key ``citations`` (lowercase)."""
    cites: List[dict] = []
    for x in p.Citations:
        if isinstance(x, PaperInfo):
            cites.append(paperinfo_to_json_dict(x))
        elif isinstance(x, dict):
            cites.append(x)
        else:
            cites.append(x)
    cited = [
        paperinfo_to_json_dict(x) if isinstance(x, PaperInfo) else x
        for x in p.CitedPapers
    ]
    return {
        "ID": p.ID,
        "Title": p.Title,
        "Year": p.Year,
        "Scholars": p.Scholars,
        "Publication": p.Publication,
        "Authors": p.Authors,
        "AuthorIDs": p.AuthorIDs,
        "Abstract": p.Abstract,
        "URL": p.URL,
        "PDF": p.PDF,
        "ScholarCitationCount": getattr(p, "ScholarCitationCount", 0),
        "citations": cites,
        "CitedPapers": cited,
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Honor citation CSV + YanjiaoChen.csv -> Results jsonl (Scholar + nested citations)."
    )
    parser.add_argument("--csv", default=DEFAULT_HONOR_CSV, help="Honor citation CSV")
    parser.add_argument(
        "--paper-csv",
        default=DEFAULT_PAPER_CSV,
        help="Paper list CSV (e.g. YanjiaoChen.csv) with ID + Title for My Cited Paper Title lookup",
    )
    parser.add_argument(
        "--output",
        default="",
        help="Output jsonl (default: same directory as honor csv, Results_<stem>.jsonl)",
    )
    parser.add_argument(
        "--delay",
        type=float,
        default=3.0,
        help="Seconds between Scholar requests",
    )
    parser.add_argument(
        "--resume",
        action="store_true",
        help="Skip rows whose (Title, Publication, Year) already exist in output file",
    )
    parser.add_argument(
        "--scholar-proxy",
        action="store_true",
        help="启用 Scholar 代理（search.py 中 SCHOLAR_PROXY；需 httpx 0.28 补丁或 httpx<0.28）",
    )
    args = parser.parse_args()

    if args.scholar_proxy or USE_PROXY:
        set_proxy(force=args.scholar_proxy)

    csv_path = os.path.abspath(args.csv)
    paper_csv_path = os.path.abspath(args.paper_csv)
    if not os.path.isfile(csv_path):
        raise FileNotFoundError(csv_path)
    if not os.path.isfile(paper_csv_path):
        raise FileNotFoundError(paper_csv_path)

    title_to_id = load_title_to_id(paper_csv_path)

    if args.output:
        out_path = os.path.abspath(args.output)
    else:
        stem = os.path.splitext(os.path.basename(csv_path))[0]
        out_dir = os.path.dirname(csv_path)
        out_path = os.path.join(out_dir, f"Results_{stem}.jsonl")

    groups = read_groups(csv_path)
    if not groups:
        raise ValueError("No rows with non-empty My Cited Paper Title.")

    done_keys: set[Tuple[str, str, str]] = set()
    if args.resume and os.path.isfile(out_path):
        with open(out_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                rec = json.loads(line)
                done_keys.add(_record_resume_key(rec))

    ordered_keys = sorted(groups.keys(), key=lambda k: (k[0].lower(), k[1], k[2]))
    next_id = 1
    existing_max = 0
    if args.resume and os.path.isfile(out_path):
        with open(out_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                rec = json.loads(line)
                try:
                    existing_max = max(existing_max, int(rec.get("ID", 0)))
                except (TypeError, ValueError):
                    pass
        next_id = existing_max + 1

    to_process = [
        (t, v, y)
        for (t, v, y) in ordered_keys
        if t and (t, v, y) not in done_keys
    ]

    mode = "a" if args.resume and os.path.isfile(out_path) else "w"
    with open(out_path, mode, encoding="utf-8") as out_f:
        for i, (title, venue, year) in enumerate(to_process):
            rows = groups[(title, venue, year)]
            paper = build_paper_info(next_id, title, venue, year)
            try:
                print(f"Searching Scholar for '{title}'")
                search_scholar(paper)
            except MaxTriesExceededException as e:
                print(f"[error] Scholar cannot be connect")
            except Exception as e:
                print(f"[warn] Scholar 查询失败 ID={next_id} {title[:60]}: {e}")
            paper.Citations = [
                build_citing_paperinfo(row, title, title_to_id) for row in rows
            ]
            out_f.write(json.dumps(paperinfo_to_json_dict(paper), ensure_ascii=False) + "\n")
            out_f.flush()
            print(f"[{next_id}] {title[:80]}{'...' if len(title) > 80 else ''}")
            next_id += 1
            if i + 1 < len(to_process):
                time.sleep(args.delay)

    print(f"Wrote {out_path}")


if __name__ == "__main__":
    main()
