"""Cross-check every number in the paper against the committed result files.

Checks
  1. Every macro in generated/numbers.tex is re-evaluated from its source file (independent reload) and must match
     the stored value and the formatted text exactly.
  2. Every macro used in the paper sources is defined.
  3. No hard-coded result number appears in the paper text. Allowed numerals: years, seasons and dates, numbers quoted
     from the literature inside \\lit{}, and the design constants listed in DESIGN (fixed by the brief, the
     configuration or the pre-registration, not results). Tables and the reproduced pre-registration are excluded
     here because check 4 covers them.
  4. Every generated table is regenerated into a temporary directory and must be byte-identical to the committed one.
  5. The abstract has at most 250 words.
  6. The top-level README.md equals its rendered template (paper/readme/README.template.md), the template prose has
     no hard-coded result numbers, and README.md plus every file in assets/ is byte-identical to a fresh regeneration
     by make_showcase.py.

    python check_numbers.py      -> paper/generated/check_report.md ; exit code 1 on any failure
"""
from __future__ import annotations

import importlib
import json
import re
import sys
import tempfile
from pathlib import Path

from pcommon import GEN, PAPER, TAB

DESIGN = {  # numeral -> reason it is allowed in prose
    "0.05": "family-wise alpha (pre-registration)", "0.10": "H-DISAGREE threshold delta (pre-registration)",
    "0.25": "test-1 failure bound / DC rho bound (pre-registration, model spec)", "1": "small integer",
    "2": "small integer", "3": "small integer", "4": "block length / small integer", "5": "small integer / 5% cap",
    "6": "bankroll in stake units k = 30/5", "10": "Elo base 10 / pi b = 10 / score grid", "100": "k = 30/0.30",
    "400": "Elo scale constant", "1X2": "market name", "2.5": "over/under 2.5 goals market", "1.00": "booksum bound",
    "1.25": "booksum bound (config)", "1.20": "booksum bound (config)", "2.0": "illustrative odds", "2.6": "illustrative odds",
    "0.30": "1% stake on $30", "0.60": "2% stake on $30", "30": "bankroll ($30)", "2,000": "bootstrap resamples / MC paths",
    "2{,}000": "bootstrap resamples", "1{,}000": "illustrative n", "1,000": "illustrative n", "350": "illustrative n",
    "50": "minimum bin size in reliability plot", "150": "bets shown in fan chart", "0.3": "CLV clip in figure",
    "0": "zero", "95": "confidence level", "90": "Monte Carlo band", "80": "power level", "11": "font size (11pt)",
    "3.12": "Python version", "4.0": "licence version (CC BY 4.0)",
}
YEAR = re.compile(r"^(19|20)\d\d$")


def strip_tex(s: str) -> str:
    s = re.sub(r"(?<!\\)%.*", "", s)
    for cmd in ("lit", "cite", "citet", "citep", "citealp", "citeauthor", "ref", "label", "input", "texttt", "url",
                "includegraphics", "begin", "end", "hyperref", "eqref", "path"):
        s = re.sub(r"\\" + cmd + r"\*?(\[[^\]]*\])?\{[^{}]*\}", " ", s)
    s = re.sub(r"\\tfrac\d\d", " ", s)                        # \tfrac12
    s = re.sub(r"\\[A-Za-z]+", " ", s)                       # macros (incl. generated numbers) removed
    s = re.sub(r"\d{4}-\d{2}-\d{2}", " ", s)                  # dates
    s = re.sub(r"\b(19|20)\d\d/\d\d\b", " ", s)               # seasons 2012/13
    s = re.sub(r"\b(Phase|Section|Table|Figure|Appendix|test|tests|Test|Tests|step|Amendment)~?\s*\d+(--\d+)?", " ", s)
    s = re.sub(r"\bSHA-256\b|\bCOVID-19\b|Bet365|\bE0|E1|N1|P1|D1|F1|I1|SP1\b", " ", s)
    return s


def check_prose():
    bad = []
    files = [PAPER / "main.tex"] + sorted((PAPER / "sections").glob("*.tex"))
    for f in files:
        for ln, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
            for tok in re.findall(r"(?<![A-Za-z_])\d+(?:\.\d+|(?:,|\{,\})\d{3}(?!\d))*", strip_tex(line)):
                tok = tok.rstrip(".,")
                if YEAR.match(tok) or tok in DESIGN:
                    continue
                bad.append(f"{f.name}:{ln}: '{tok}' in: {line.strip()[:110]}")
    return bad


def check_macros():
    import numbers_spec
    importlib.reload(numbers_spec)
    import make_numbers
    importlib.reload(make_numbers)
    stored = json.loads((GEN / "numbers.json").read_text(encoding="utf-8"))
    tex = dict(re.findall(r"\\newcommand\{\\([A-Za-z]+)\}\{(.*)\}", (GEN / "numbers.tex").read_text(encoding="utf-8")))
    errors, n = [], 0
    for name, src, expr, fmt in numbers_spec.S:
        make_numbers._cache.clear()
        v = make_numbers.evaluate(src, expr)
        s = make_numbers.fmt(v, fmt)
        n += 1
        if name not in stored:
            errors.append(f"{name}: missing from numbers.json")
            continue
        sv = stored[name]["value"]
        if isinstance(v, float) and abs(v - sv) > 1e-9 * max(1.0, abs(v)):
            errors.append(f"{name}: value {v} != stored {sv}")
        if s != stored[name]["text"] or tex.get(name) != s:
            errors.append(f"{name}: text '{s}' != stored '{stored[name]['text']}' / tex '{tex.get(name)}'")
    used = set()
    for f in [PAPER / "main.tex"] + sorted((PAPER / "sections").glob("*.tex")):
        used |= set(re.findall(r"\\([A-Za-z]+)", f.read_text(encoding="utf-8")))
    undefined = sorted(u for u in used if u not in tex and _looks_like_number_macro(u))
    unused = sorted(set(tex) - used)
    return n, errors, undefined, unused


def _looks_like_number_macro(u):
    return bool(re.match(r"^(N[A-Z]|LogLoss|Ho|Xp|Th|MC|Path|DLL|Dev|Cal|LL|RPS|Global|STwo|Best|Outlier|MaxRaw|CSoft|HDis|Fav|CFour|"
                         r"Plc|Hyp|Cfg|DQ|Pin|Power|PFail|Exp|MDE|SD|Noise|Need|Size|Stake|Five|Bets)", u))


def check_tables():
    import make_tables
    importlib.reload(make_tables)
    diffs = []
    with tempfile.TemporaryDirectory() as tmp:
        make_tables.TAB = Path(tmp)
        for f in make_tables.ALL:
            f()
        for p in sorted(Path(tmp).glob("*.tex")):
            committed = TAB / p.name
            if not committed.exists() or committed.read_text(encoding="utf-8") != p.read_text(encoding="utf-8"):
                diffs.append(p.name)
        n = len(list(Path(tmp).glob("*.tex")))
    return n, diffs


def check_abstract():
    tex = dict(re.findall(r"\\newcommand\{\\([A-Za-z]+)\}\{(.*)\}", (GEN / "numbers.tex").read_text(encoding="utf-8")))
    a = (PAPER / "sections" / "00_abstract.tex").read_text(encoding="utf-8")
    a = a.split("\\begin{abstract}")[1].split("\\end{abstract}")[0]
    a = re.sub(r"\\([A-Za-z]+)\{\}", lambda m: tex.get(m.group(1), m.group(1)), a)
    a = re.sub(r"\\([A-Za-z]+)", lambda m: tex.get(m.group(1), " "), a)
    words = [w for w in re.split(r"\s+", re.sub(r"[{}$]", " ", a)) if re.search(r"[A-Za-z0-9]", w)]
    return len(words)


README_ALLOW = {"1.10": "favourite odds band edge (E7 design)", "1.20": "favourite odds band edge (E7 design)",
                 "1.30": "favourite odds band edge (E7 design)", "4.0": "licence version (CC BY 4.0)",
                 "3.12": "Python version", "2.5": "over/under 2.5 goals market", "10": "10-point edge threshold (design)",
                 "1": "small integer", "2": "small integer", "3": "small integer", "4": "small integer",
                 "5": "small integer", "6": "small integer", "7": "small integer", "0": "zero",
                 "95": "confidence level"}


def check_readme():
    """README.md must equal the rendered template; the template's prose may hold no hard-coded result numbers; every
    generated asset (assets/*) and README.md must be byte-identical to a fresh regeneration."""
    import make_showcase
    importlib.reload(make_showcase)
    problems = []
    tpl = make_showcase.TEMPLATE.read_text(encoding="utf-8")
    try:
        rendered = make_showcase.render_readme(tpl)
    except KeyError as e:
        return [str(e)], [], set()
    if not make_showcase.README.exists() or make_showcase.README.read_text(encoding="utf-8") != rendered:
        problems.append("README.md differs from the rendered template (run make_showcase.py)")
    prose = []
    s = re.sub(r"```.*?```", " ", tpl, flags=re.S)             # code blocks (commands, BibTeX, diagram labels)
    s = re.sub(r"`[^`]*`", " ", s)                              # inline code (paths, commands)
    s = re.sub(r"\{\{[A-Za-z]+\}\}", " ", s)                    # generated numbers
    s = re.sub(r"<[^>]+>", " ", s)                              # HTML tags and their attributes (image URLs)
    s = re.sub(r"\]\([^)]*\)", "] ", s)                         # link targets
    s = re.sub(r"https?://\S+", " ", s)
    s = re.sub(r"\b(19|20)\d\d/\d\d\+?", " ", s)                # seasons
    s = re.sub(r"\bSHA-256\b", " ", s)
    for ln, line in enumerate(s.splitlines(), 1):
        for tok in re.findall(r"(?<![A-Za-z_])\d+(?:\.\d+|,\d{3}(?!\d))*", line):
            tok = tok.rstrip(".,")
            if not (YEAR.match(tok) or tok in README_ALLOW):
                prose.append(f"README.template.md:{ln}: '{tok}' in: {line.strip()[:100]}")
    with tempfile.TemporaryDirectory() as tmp:
        ta, tr = Path(tmp) / "assets", Path(tmp) / "README.md"
        make_showcase.build(ta, tr)
        def norm(p):  # text assets may be checked out with CRLF; images must match byte for byte
            b = p.read_bytes()
            return b.replace(b"\r\n", b"\n") if p.suffix in (".svg", ".md") else b
        fresh = {p.name: norm(p) for p in ta.iterdir()}
        have = {p.name: norm(p) for p in make_showcase.ASSETS.iterdir()} if make_showcase.ASSETS.exists() else {}
        for name in sorted(set(fresh) | set(have)):
            if fresh.get(name) != have.get(name):
                problems.append(f"assets/{name} differs from a fresh regeneration")
    return problems, prose, set(re.findall(r"\{\{([A-Za-z]+)\}\}", tpl))


def main():
    n, errors, undefined, unused = check_macros()
    n_tab, tdiff = check_tables()
    prose = check_prose()
    words = check_abstract()
    rd_problems, rd_prose, rd_used = check_readme()
    unused = sorted(set(unused) - rd_used)
    prose += rd_prose
    errors += rd_problems
    ok = not errors and not undefined and not tdiff and not prose and words <= 250
    rep = ["# Number cross-check", "", f"Result: **{'PASS' if ok else 'FAIL'}**", "",
           f"- Macros re-evaluated from source files: {n}; mismatches: {len(errors)}",
           f"- Macros used but undefined: {len(undefined)} {undefined if undefined else ''}",
           f"- Macros defined but unused in text: {len(unused)} (allowed; listed below)",
           f"- Tables regenerated: {n_tab}; differing from committed: {len(tdiff)} {tdiff if tdiff else ''}",
           f"- Hard-coded numerals in prose outside the allowlist: {len(prose)}",
           f"- Abstract words: {words} (limit 250)",
           f"- README.md and assets/: {len(rd_used)} numbers from numbers.json; regeneration/template problems: "
           f"{len(rd_problems)}", ""]
    if errors:
        rep += ["## Mismatches", *[f"- {e}" for e in errors], ""]
    if prose:
        rep += ["## Hard-coded numerals", *[f"- {e}" for e in prose], ""]
    rep += ["## Unused macros", ", ".join(unused), ""]
    (GEN / "check_report.md").write_text("\n".join(rep), encoding="utf-8")
    print("\n".join(rep[:10]))
    if prose:
        print("\n".join(prose[:60]))
    if errors:
        print("\n".join(errors[:20]))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
