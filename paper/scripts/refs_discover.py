"""Discovery helper: query Crossref for candidate records of each intended reference (top hits printed).

    python refs_discover.py queries.txt out.json      (queries.txt lines: key|free-text query)

The chosen records were copied into paper/references.bib; verify_refs.py then re-checks every bib entry
against Crossref (by DOI), arXiv or the other registries listed in the entry."""
import json
import sys
import time
import urllib.parse
import urllib.request

UA = {"User-Agent": "edgelab-refcheck/1.0"}


def main():
    lines = open(sys.argv[1], encoding="utf-8").read().splitlines()
    out = {}
    for key, q in (l.split("|", 1) for l in lines if "|" in l):
        url = ("https://api.crossref.org/works?rows=3&select=DOI,title,author,issued,container-title,volume,issue,page,type"
               "&query.bibliographic=" + urllib.parse.quote(q))
        try:
            req = urllib.request.Request(url, headers=UA)
            items = json.load(urllib.request.urlopen(req, timeout=60))["message"]["items"]
        except Exception as e:  # noqa: BLE001
            items = [{"error": str(e)}]
        out[key] = items
        for it in items[:3]:
            if "error" in it:
                print(key, "ERROR", it["error"])
                continue
            au = "; ".join(f"{a.get('family', '')}, {a.get('given', '')}" for a in it.get("author", [])[:5])
            yr = it.get("issued", {}).get("date-parts", [[None]])[0][0]
            print(f"{key:18s} {yr} | {it['DOI']} | {(it.get('title') or [''])[0][:80]} | "
                  f"{(it.get('container-title') or [''])[0][:40]} {it.get('volume', '')}({it.get('issue', '')}):"
                  f"{it.get('page', '')} | {au}")
        print()
        time.sleep(0.3)
    json.dump(out, open(sys.argv[2], "w", encoding="utf-8"), indent=1)


if __name__ == "__main__":
    main()
