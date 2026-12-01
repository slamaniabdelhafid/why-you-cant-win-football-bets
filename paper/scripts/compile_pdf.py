"""Compile the typeset paper (paper/main.pdf) with MiKTeX: pdflatex, bibtex, pdflatex, pdflatex.

Reports LaTeX errors, undefined references/citations and overfull boxes (> 1pt) from main.log.
    python compile_pdf.py
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

from pcommon import GEN, PAPER


def find(exe):
    cands = [shutil.which(exe), Path(os.environ.get("LOCALAPPDATA", "")) / "Programs/MiKTeX/miktex/bin/x64" / f"{exe}.exe"]
    for c in cands:
        if c and Path(c).exists():
            return str(c)
    sys.exit(f"{exe} not found: install MiKTeX (see paper/README.md)")


def run(args):
    r = subprocess.run(args, cwd=PAPER, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.returncode


def main():
    pdflatex, bibtex = find("pdflatex"), find("bibtex")
    for step in ([pdflatex, "-interaction=nonstopmode", "main.tex"], [bibtex, "main"],
                 [pdflatex, "-interaction=nonstopmode", "main.tex"], [pdflatex, "-interaction=nonstopmode", "main.tex"]):
        run(step)
    log = (PAPER / "main.log").read_text(encoding="utf-8", errors="replace")
    errors = re.findall(r"^! .*", log, re.M)
    undefined = re.findall(r".*(?:Reference|Citation) `[^']+' .*undefined.*", log)
    overfull = [(float(m.group(1)), m.group(2)) for m in re.finditer(r"^Overfull \\hbox \(([\d.]+)pt too wide\) (.*)", log, re.M)]
    big = [o for o in overfull if o[0] > 1.0]
    pages = re.search(r"Output written on main.pdf \((\d+) pages", log)
    rep = [f"errors: {len(errors)}", *errors[:10], f"undefined references/citations: {len(undefined)}", *undefined[:10],
           f"overfull hboxes > 1pt: {len(big)}", *[f"  {w:.1f}pt {where}" for w, where in sorted(big, reverse=True)[:25]],
           f"pages: {pages.group(1) if pages else 'NO PDF'}"]
    (GEN / "latex_report.txt").write_text("\n".join(rep) + "\n", encoding="utf-8")
    print("\n".join(rep))
    if pages:
        (GEN / "page_count_pdf.txt").write_text(pages.group(1), encoding="utf-8")
    sys.exit(1 if errors or undefined or not pages else 0)


if __name__ == "__main__":
    main()
