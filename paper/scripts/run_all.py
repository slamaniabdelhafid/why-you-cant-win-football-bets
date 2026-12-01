"""Regenerate everything in the paper from committed results, then cross-check.

    cd paper/scripts && PYTHONUTF8=1 python run_all.py [--with-data] [--refs]

--with-data  also rerun analysis_data.py (needs the database and the Phase 3 caches; slow)
--refs       also re-verify references against Crossref/arXiv (needs network)
--pdf        also compile the typeset paper/main.pdf with MiKTeX (pdflatex + bibtex)
"""
import subprocess
import sys

PY = sys.executable
steps = []
if "--with-data" in sys.argv:
    steps.append(["analysis_data.py"])
steps += [["make_numbers.py"], ["make_tables.py"], ["make_figures.py"], ["build.py"], ["make_showcase.py"], ["check_numbers.py"]]
if "--refs" in sys.argv:
    steps.append(["verify_refs.py"])
if "--pdf" in sys.argv:
    steps.append(["compile_pdf.py"])
for s in steps:
    print(">>", " ".join(s), flush=True)
    r = subprocess.run([PY, *s])
    if r.returncode:
        sys.exit(f"step failed: {s}")
print("all steps passed")
