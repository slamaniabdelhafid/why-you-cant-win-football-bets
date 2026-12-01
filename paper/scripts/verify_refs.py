"""Verify every entry of paper/references.bib against an authoritative registry.

* entries with a DOI: Crossref record (title similarity, first-author surname, year +-1 for online-first, volume, first page)
* arXiv entries: arXiv API title
* other entries: checked by web search during writing; the registry/record used is listed in MANUAL below.

    python verify_refs.py      -> paper/refs_verification.md ; exit code 1 if any DOI/arXiv check fails
"""
from __future__ import annotations

import difflib
import json
import re
import sys
import time
import unicodedata
import urllib.parse
import urllib.request
from pathlib import Path

PAPER = Path(__file__).resolve().parents[1]
UA = {"User-Agent": "edgelab-refcheck/1.0"}

MANUAL = {  # key -> (registry record used to verify, what was checked)
    "ke2017": ("NeurIPS proceedings metadata (papers.nips.cc ...6449f44a...-Metadata.json) and mlanthology.org",
               "authors, title, NIPS 2017, pages 3146-3154"),
    "holm1979": ("JSTOR stable 4615733 (first-page scan) and citing papers (Hochberg 1988, Hommel 1988)",
                 "author, title, Scand. J. Statist. 6(2):65-70"),
    "hayek1945": ("JSTOR stable 1809376; Econlib reprint with original pagination", "AER 35(4):519-530"),
    "grossman1980": ("RePEc/EconPapers RePEc:aea:aecrev:v:70:y:1980:i:3:p:393-408", "AER 70(3):393-408"),
    "elo1978": ("Publisher/bookseller records (Arco 1978, ISBN 0-668-04721-6) and Wikipedia biography", "title, publisher, year"),
    "feller1968": ("Wiley catalogue (ISBN 978-0-471-25708-0) and MacTutor reviews", "3rd edition 1968, ch. on random walks and ruin"),
    "covers2025": ("Covers.com article read 2026-11-30 (secondary report of a Massachusetts Gaming Commission staff memo)",
                   "0.64% of MA accounts limited as of 10 Dec 2024; consistent closing-line beaters more likely to have lowered limits"),
    "footballdata": ("Website used as the data source throughout the project", "URL"),
}


def norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", re.sub(r"[{}\\'\"`~^]|\\[a-z]+", "", s or "")).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9 ]", " ", s.lower()).split().__str__()


def words(s: str) -> str:
    s = re.sub(r"\\['\"`^~=.]", "", s or "")           # accent commands: {\'a} -> a
    s = re.sub(r"\\(?:v|u|H|c|aa|o|O|i|l)(?=[{ ])", "", s)  # letter accents/specials: {\v{c}} -> c
    s = re.sub(r"\\[a-zA-Z]+|[{}\\]", "", s)
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"<[^>]+>", " ", s)
    return " ".join(re.sub(r"[^a-z0-9 ]", " ", s).split())


def parse_bib(text: str) -> dict:
    out = {}
    for m in re.finditer(r"@(\w+)\{([^,]+),(.*?)\n(?=@|\Z)", text, re.S):
        typ, key, body = m.group(1).lower(), m.group(2).strip(), m.group(3)
        fields = {}
        for f in re.finditer(r"(\w+)\s*=\s*\{((?:[^{}]|\{(?:[^{}]|\{[^{}]*\})*\})*)\}", body):
            fields[f.group(1).lower()] = f.group(2)
        fields["_type"] = typ
        out[key] = fields
    return out


def get_json(url):
    for attempt in range(5):
        try:
            return json.load(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60))
        except Exception:  # noqa: BLE001
            time.sleep(3 * (attempt + 1))
    return None


def first_surname(author_field: str) -> str:
    a = author_field.split(" and ")[0]
    return words(a.split(",")[0] if "," in a else a.split()[-1])


def check_doi(key, f):
    rec = get_json("https://api.crossref.org/works/" + urllib.parse.quote(f["doi"], safe="/()<>;:.-_"))
    if rec is None:
        return False, "Crossref lookup failed"
    m = rec["message"]
    problems = []
    t_bib, t_cr = words(f.get("title", "")), words((m.get("title") or [""])[0] + " " + " ".join(m.get("subtitle") or []))
    sim = difflib.SequenceMatcher(None, t_bib, t_cr).ratio()
    if sim < 0.85 and not (t_bib in t_cr or t_cr in t_bib):
        problems.append(f"title similarity {sim:.2f} (Crossref: '{(m.get('title') or [''])[0]}')")
    cr_auth = [words(a.get("family", "")) for a in m.get("author", [])]
    if f.get("author", "").startswith("{{"):
        pass
    elif cr_auth and first_surname(f["author"]) not in cr_auth[0] and cr_auth[0] not in first_surname(f["author"]):
        problems.append(f"first author '{first_surname(f['author'])}' vs Crossref '{cr_auth[0]}'")
    years = set()
    for k in ("published-print", "issued", "published-online", "published"):
        if m.get(k, {}).get("date-parts", [[None]])[0][0]:
            years.add(m[k]["date-parts"][0][0])
    if years and all(abs(int(f.get("year", 0)) - y) > 1 for y in years):
        problems.append(f"year {f.get('year')} vs Crossref {sorted(years)}")
    if m.get("volume") and f.get("volume") and m["volume"] != f["volume"]:
        problems.append(f"volume {f.get('volume')} vs {m['volume']}")
    if m.get("page") and f.get("pages"):
        if m["page"].split("-")[0].lower() != f["pages"].split("-")[0].lower():
            problems.append(f"first page {f['pages']} vs {m['page']}")
    detail = f"Crossref: {(m.get('container-title') or [''])[0]} {m.get('volume', '')}({m.get('issue', '')}):{m.get('page', '')}, {sorted(years)}"
    return not problems, ("; ".join(problems) or "ok") + " | " + detail


def check_arxiv(key, f):
    for attempt in range(4):
        try:
            x = urllib.request.urlopen(f"https://export.arxiv.org/api/query?id_list={f['eprint']}", timeout=60).read().decode()
            break
        except Exception:  # noqa: BLE001
            time.sleep(3 * (attempt + 1))
            x = ""
    titles = re.findall(r"<title>(.*?)</title>", x, re.S)
    t = words(titles[1]) if len(titles) > 1 else ""
    sim = difflib.SequenceMatcher(None, words(f["title"]), t).ratio()
    return sim > 0.85, f"arXiv title similarity {sim:.2f} ('{titles[1].strip() if len(titles) > 1 else 'not found'}')"


def main():
    bib = parse_bib((PAPER / "references.bib").read_text(encoding="utf-8"))
    rows, failed = [], 0
    for key, f in bib.items():
        if "doi" in f:
            ok, msg = check_doi(key, f)
            how = "Crossref DOI " + f["doi"]
            time.sleep(0.5)
        elif "eprint" in f:
            ok, msg = check_arxiv(key, f)
            how = "arXiv " + f["eprint"]
        elif key in MANUAL:
            ok, msg = True, MANUAL[key][1]
            how = "Manual: " + MANUAL[key][0]
        else:
            ok, msg, how = False, "no DOI, arXiv id or manual record", "-"
        failed += not ok
        rows.append(f"| `{key}` | {'PASS' if ok else '**FAIL**'} | {how} | {msg.replace('|', '/')} |")
        print(key, "PASS" if ok else "FAIL", msg[:150])
    md = ["# Reference verification", "", f"{len(bib)} entries; {len(bib) - failed} pass, {failed} fail. "
          "Generated by `paper/scripts/verify_refs.py`.", "", "| key | result | verified against | details |",
          "|---|---|---|---|", *rows, ""]
    (PAPER / "refs_verification.md").write_text("\n".join(md), encoding="utf-8")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
