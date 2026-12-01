"""Showcase assets and the top-level README, generated from committed result files only.

    cd paper/scripts && PYTHONUTF8=1 python make_showcase.py

Writes
  assets/hero.svg, assets/scoreboard.svg, assets/social-preview.svg, assets/social-preview.png
  assets/fig_*.png (seven README figures)
  README.md (rendered from paper/readme/README.template.md; every {{Macro}} comes from generated/numbers.json)

Every number shown in an asset or the README comes either from generated/numbers.json (built from result files by
make_numbers.py and re-checked by check_numbers.py) or is read directly from a committed result file below.
check_numbers.py regenerates all of this into a temporary directory and requires byte-identical output.
"""
from __future__ import annotations

import io
import json
import math
import re
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from pcommon import DATA, GEN, HO, P3, P4, PAPER, ROOT  # noqa: E402

ASSETS = ROOT / "assets"
TEMPLATE = PAPER / "readme" / "README.template.md"
README = ROOT / "README.md"
REPO_URL = "https://github.com/slamaniabdelhafid/why-you-cant-win-football-bets"

# ---- palette: validated (dataviz validate_palette.js, dark mode, surface #0e2219): GREEN/RED pass all checks.
BG = "#0e2219"        # deep pitch
BG2 = "#123123"       # lighter stripe
LINE = "#2f6e4f"      # pitch markings
TEXT = "#eef3ee"      # chalk
MUTED = "#a3bdb0"
GRID = "#21443a"
GREEN = "#46b585"     # pitch green (series)
RED = "#e8473d"       # red card (series)
RED_TEXT = "#ff7a70"  # red for text on dark (contrast)
YELLOW = "#f2c230"    # yellow card: single highlight only, never a series
CHALK = "#cfdcd3"
SANS = "'Segoe UI', 'Helvetica Neue', Helvetica, Arial, sans-serif"
MONO = "Consolas, 'DejaVu Sans Mono', Menlo, 'Courier New', monospace"


# ------------------------------------------------------------------------------------------------ numbers
def numbers() -> dict:
    return json.loads((GEN / "numbers.json").read_text(encoding="utf-8"))


def tex2txt(s: str) -> str:
    """LaTeX macro text (as written by make_numbers.py) -> plain Unicode text."""
    s = re.sub(r"\\ensuremath\{([0-9.]+)\\times10\^\{(-?\d+)\}\}",
               lambda m: f"{m.group(1)} × 10{str(m.group(2)).translate(str.maketrans('-0123456789', '⁻⁰¹²³⁴⁵⁶⁷⁸⁹'))}", s)
    s = s.replace("\\ensuremath{-}", "−").replace("\\ensuremath{<0.001}", "<0.001").replace("{,}", ",")
    s = s.replace("\\%", "%").replace("\\$", "$")
    if "\\" in s or "{" in s:
        raise ValueError(f"unconverted LaTeX in number text: {s!r}")
    return s


class N:
    """Attribute access to formatted numbers: N().HoTwoCLV -> '−3.1%'."""

    def __init__(self):
        self._d = numbers()

    def __getattr__(self, k):
        return tex2txt(self._d[k]["text"])


def esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


# ------------------------------------------------------------------------------------------------ SVG pieces
def pitch_background(w, h, rx=18, halfway=None):
    stripes = "".join(f'<rect x="{x}" y="0" width="64" height="{h}" fill="{BG2}"/>' for x in range(64, w - 64, 128))
    hx = halfway if halfway is not None else int(w * 0.69)
    cy = h // 2
    box_h = min(260, int(h * 0.62))
    lines = (f'<rect x="22" y="22" width="{w - 44}" height="{h - 44}" rx="4"/>'
             f'<line x1="{hx}" y1="22" x2="{hx}" y2="{h - 22}"/>'
             f'<circle cx="{hx}" cy="{cy}" r="{int(h * 0.24)}"/>'
             f'<rect x="{w - 22 - 150}" y="{cy - box_h // 2}" width="150" height="{box_h}"/>'
             f'<rect x="{w - 22 - 56}" y="{cy - box_h // 4}" width="56" height="{box_h // 2}"/>'
             f'<path d="M {w - 172} {cy - 58} A 70 70 0 0 0 {w - 172} {cy + 58}"/>')
    # Plain fills only (no gradients or clip paths), so browsers and simple rasterisers render it identically.
    return (f'<rect width="{w}" height="{h}" rx="{rx}" fill="{BG}"/>'
            f'<g opacity="0.45">{stripes}</g>'
            f'<g fill="none" stroke="{LINE}" stroke-width="3" opacity="0.9">{lines}</g>'
            f'<circle cx="{hx}" cy="{cy}" r="5" fill="{LINE}"/>')


def _pent(cx, cy, r, rot):
    pts = [(cx + r * math.cos(math.radians(rot + 72 * k)), cy + r * math.sin(math.radians(rot + 72 * k))) for k in range(5)]
    return " ".join(f"{x:.1f},{y:.1f}" for x, y in pts), pts


def football(cx, cy, r, uid="b"):
    """Stylised ball drawn entirely inside its circle (no clip path, no gradient)."""
    centre, cpts = _pent(cx, cy, 0.30 * r, -90)
    outer, seams = [], []
    for k in range(5):
        a = -90 + 36 + 72 * k
        ox, oy = cx + 0.73 * r * math.cos(math.radians(a)), cy + 0.73 * r * math.sin(math.radians(a))
        poly, _ = _pent(ox, oy, 0.21 * r, a)
        outer.append(f'<polygon points="{poly}"/>')
    for x, y in cpts:  # seams from each central vertex out to the rim
        dx, dy = (x - cx) / (0.30 * r), (y - cy) / (0.30 * r)
        seams.append(f'<line x1="{x:.1f}" y1="{y:.1f}" x2="{cx + dx * 0.97 * r:.1f}" y2="{cy + dy * 0.97 * r:.1f}"/>')
    return (f'<ellipse cx="{cx + 8}" cy="{cy + r + 10}" rx="{r * 0.9:.0f}" ry="{r * 0.16:.0f}" fill="#000" opacity="0.35"/>'
            f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="#f3f4ef"/>'
            f'<circle cx="{cx - 0.3 * r:.1f}" cy="{cy - 0.35 * r:.1f}" r="{0.45 * r:.1f}" fill="#ffffff" opacity="0.6"/>'
            f'<g stroke="#1b211e" stroke-width="2.2">{"".join(seams)}</g>'
            f'<g fill="#1b211e">{"".join(outer)}<polygon points="{centre}"/></g>'
            f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="#0b0f0d" stroke-width="3"/>')


def bet_slip(x, y, rot, stake, odds="1.25", scale=1.0):
    """A torn betting slip with a LOST stamp. Fictitious content; the odds value is an illustrative favourite price."""
    w, h, tear = 210, 272, 190
    zig = " ".join(f"L {w - k * 15} {tear + (8 if k % 2 else -6)}" for k in range(0, 15)) + f" L 0 {tear}"
    upper = f"M 0 0 L {w} 0 L {w} {tear} {zig} Z"
    zig2 = " ".join(f"L {k * 15} {tear + (8 if k % 2 else -6)}" for k in range(1, 15))
    lower = f"M 0 {tear} {zig2} L {w} {tear} L {w} {h} L 0 {h} Z"
    row = (lambda yy, a, b, col="#26302b", wt="400":
           f'<text x="16" y="{yy}" fill="{col}" font-weight="{wt}">{a}</text>'
           f'<text x="{w - 16}" y="{yy}" fill="{col}" font-weight="{wt}" text-anchor="end">{b}</text>')
    bars = "".join(f'<rect x="{20 + k * 7}" y="{tear + 30}" width="{3 if k % 3 else 5}" height="34" fill="#26302b"/>'
                   for k in range(24))
    return (f'<g transform="translate({x} {y}) rotate({rot}) scale({scale})" font-family="{MONO}" font-size="14">'
            f'<path d="{upper}" fill="#f6f2e7"/>'
            f'<rect x="0" y="0" width="{w}" height="40" fill="#1d2622"/>'
            f'<text x="16" y="27" fill="#f6f2e7" font-size="17" font-weight="700" letter-spacing="2">BET SLIP</text>'
            f'<line x1="16" y1="58" x2="{w - 16}" y2="58" stroke="#9aa39e" stroke-dasharray="4 3"/>'
            + row(82, "SINGLE", "1X2") + row(106, "Favourite", "WIN") + row(130, "Odds", odds)
            + row(154, "Stake", stake) + row(178, "Returns", "$0.00", "#c0322a", "700")
            + f'<g transform="translate(10 18) rotate(7 105 230)"><path d="{lower}" fill="#ebe6d8"/>{bars}</g>'
            f'<g transform="translate(105 120) rotate(-17)"><rect x="-74" y="-30" width="148" height="58" rx="6" '
            f'fill="none" stroke="{RED}" stroke-width="5"/><text x="0" y="16" text-anchor="middle" font-family="{SANS}" '
            f'font-size="42" font-weight="900" fill="{RED}" letter-spacing="4">LOST</text></g></g>')


def svg_doc(w, h, title, desc, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" '
            f'aria-labelledby="title desc"><title id="title">{esc(title)}</title><desc id="desc">{esc(desc)}</desc>'
            f'{body}</svg>\n')


def hero_svg(n: N) -> str:
    w, h = 1280, 400
    sub2 = f"{n.NLeagues} leagues · {n.NMatchesAll} matches · {n.NTally} strategies tested"
    body = (pitch_background(w, h, halfway=880)
            + bet_slip(1010, 52, 9, stake=n.CfgStake + ".00")
            + football(918, 292, 58)
            + f'<g stroke="{CHALK}" stroke-width="3" stroke-linecap="round" opacity="0.45">'
              f'<line x1="808" y1="272" x2="846" y2="272"/><line x1="796" y1="292" x2="840" y2="292"/>'
              f'<line x1="808" y1="312" x2="846" y2="312"/></g>'
            + f'<g font-family="{SANS}">'
              f'<rect x="64" y="70" width="20" height="28" rx="3" fill="{YELLOW}" transform="rotate(-10 74 84)"/>'
              f'<text x="100" y="92" fill="#9fd3b6" font-size="16" font-weight="700" letter-spacing="3">'
              f'PRE-REGISTERED RESEARCH PAPER</text>'
              f'<text x="62" y="170" fill="{TEXT}" font-size="56" font-weight="800" textLength="640" '
              f'lengthAdjust="spacingAndGlyphs">This is exactly why you</text>'
              f'<text x="62" y="236" fill="{TEXT}" font-size="56" font-weight="800" textLength="700" '
              f'lengthAdjust="spacingAndGlyphs"><tspan fill="{RED_TEXT}">can\'t win</tspan> at football bets</text>'
              f'<text x="64" y="294" fill="#cfe3d7" font-size="22" font-weight="600">The closing line, the margin and '
              f'the maths, tested properly</text>'
              f'<text x="64" y="330" fill="{MUTED}" font-size="19">{esc(sub2)}</text>'
              f'<text x="64" y="366" fill="{MUTED}" font-size="15" letter-spacing="1">Abdelhafid Slamani · 2026</text></g>')
    return svg_doc(w, h, "This is exactly why you can't win at football bets",
                   f"A pre-registered research paper: {sub2}. A football and a torn betting slip stamped LOST on a "
                   f"football pitch.", body)


def scoreboard_svg(n: N) -> str:
    w, h = 960, 360
    rows = [("TEST 1", "Do the models add information to the closing odds?", f"b = {n.HoTOneB}", False),
            ("TEST 2", "Back what the market likes more than the model", f"CLV {n.HoTwoCLV}", False),
            ("TEST 3", "Soft-bookmaker prices above the consensus", f"CLV {n.HoThreeCLV}", True)]
    out = []
    for i, (t, q, stat, ok) in enumerate(rows):
        y = 186 + 46 * i
        chip = GREEN if ok else RED
        out.append(f'<text x="44" y="{y}" fill="{MUTED}" font-size="17" font-weight="700">{t}</text>'
                   f'<text x="130" y="{y}" fill="{TEXT}" font-size="17">{esc(q)}</text>'
                   f'<text x="700" y="{y}" fill="{TEXT}" font-size="17" text-anchor="end">{esc(stat)}</text>'
                   f'<rect x="718" y="{y - 20}" width="104" height="28" rx="4" fill="{chip}"/>'
                   f'<text x="770" y="{y}" fill="#0b130f" font-size="15" font-weight="800" text-anchor="middle">'
                   f'{"SUCCESS" if ok else "FAILURE"}</text>')
        if ok:
            out.append(f'<rect x="834" y="{y - 20}" width="88" height="28" rx="4" fill="{YELLOW}"/>'
                       f'<text x="878" y="{y}" fill="#0b130f" font-size="15" font-weight="800" text-anchor="middle">'
                       f'VAR ▸</text>')
    body = (f'<defs><linearGradient id="sb" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#141c19"/>'
            f'<stop offset="1" stop-color="#0b100e"/></linearGradient>'
            f'<pattern id="led" width="6" height="6" patternUnits="userSpaceOnUse"><circle cx="3" cy="3" r="1" '
            f'fill="#ffffff" opacity="0.05"/></pattern></defs>'
            f'<rect width="{w}" height="{h}" rx="18" fill="#0e1412"/><rect width="{w}" height="{h}" rx="18" fill="url(#sb)"/><rect width="{w}" height="{h}" rx="18" fill="url(#led)"/>'
            f'<rect x="10" y="10" width="{w - 20}" height="{h - 20}" rx="12" fill="none" stroke="#2a3631" stroke-width="2"/>'
            f'<g font-family="{MONO}">'
            f'<text x="{w // 2}" y="46" fill="{MUTED}" font-size="15" font-weight="700" text-anchor="middle" '
            f'letter-spacing="4">FULL TIME · LOCKED HOLDOUT 2024/25–2025/26</text>'
            f'<text x="250" y="114" fill="{TEXT}" font-size="30" font-weight="800" text-anchor="end" letter-spacing="3">BETTOR</text>'
            f'<rect x="282" y="66" width="396" height="66" rx="8" fill="#050807"/>'
            f'<text x="{w // 2}" y="118" fill="{YELLOW}" font-size="58" font-weight="800" text-anchor="middle">'
            f'{n.RdNSuccess}*  –  {n.RdNFailure}</text>'
            f'<text x="710" y="114" fill="{TEXT}" font-size="30" font-weight="800" letter-spacing="3">BOOKMAKER</text>'
            + "".join(out)
            + f'<text x="{w // 2}" y="330" fill="{MUTED}" font-size="14" text-anchor="middle">* goal under VAR review: '
              f'{n.HoThreeShareOneX} of its bets priced by one bookmaker in one season · no test showed significant profit</text>'
              f'</g>')
    return svg_doc(w, h, f"Full time: Bettor {n.RdNSuccess}, Bookmaker {n.RdNFailure}",
                   f"Scoreboard of the three pre-registered holdout tests. Test 1 FAILURE (b = {n.HoTOneB}); test 2 "
                   f"FAILURE (CLV {n.HoTwoCLV}); test 3 SUCCESS (CLV {n.HoThreeCLV}), under review because "
                   f"{n.HoThreeShareOneX} of its bets came from one bookmaker in one season. No test showed significant "
                   f"profit.", body)


def social_svg(n: N) -> str:
    w, h = 1280, 640
    body = (pitch_background(w, h, rx=0, halfway=900)
            + bet_slip(1030, 150, 9, stake=n.CfgStake + ".00", scale=1.15)
            + football(930, 470, 72, uid="sb")
            + f'<g font-family="{SANS}">'
              f'<rect x="72" y="96" width="22" height="30" rx="3" fill="{YELLOW}" transform="rotate(-10 83 111)"/>'
              f'<text x="110" y="120" fill="#9fd3b6" font-size="20" font-weight="700" letter-spacing="3">'
              f'PRE-REGISTERED RESEARCH PAPER</text>'
              f'<text x="70" y="226" fill="{TEXT}" font-size="70" font-weight="800">This is exactly</text>'
              f'<text x="70" y="310" fill="{TEXT}" font-size="70" font-weight="800">why you <tspan fill="{RED_TEXT}">'
              f'can\'t win</tspan></text>'
              f'<text x="70" y="394" fill="{TEXT}" font-size="70" font-weight="800">at football bets</text>'
              f'<text x="72" y="456" fill="#cfe3d7" font-size="26" font-weight="600">{n.NLeagues} leagues · '
              f'{n.NMatchesAll} matches · {n.NTally} strategies tested</text>'
              f'<rect x="72" y="494" width="420" height="64" rx="8" fill="#050807" opacity="0.85"/>'
              f'<text x="282" y="537" fill="{YELLOW}" font-family="{MONO}" font-size="28" font-weight="800" '
              f'text-anchor="middle">BETTOR {n.RdNSuccess}* – {n.RdNFailure} BOOKMAKER</text>'
              f'<text x="72" y="596" fill="{MUTED}" font-size="20">Abdelhafid Slamani · 2026 · '
              f'github.com/slamaniabdelhafid/why-you-cant-win-football-bets</text></g>')
    return svg_doc(w, h, "This is exactly why you can't win at football bets", "Social preview image.", body)


# ------------------------------------------------------------------------------------------------ figures
def style():
    plt.rcParams.update({
        "figure.facecolor": BG, "axes.facecolor": BG, "savefig.facecolor": BG, "axes.edgecolor": GRID,
        "axes.labelcolor": MUTED, "xtick.color": MUTED, "ytick.color": MUTED, "text.color": TEXT,
        "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8, "axes.axisbelow": True,
        "axes.spines.top": False, "axes.spines.right": False, "font.size": 12, "axes.titlesize": 13,
        "axes.titlecolor": TEXT, "axes.titleweight": "bold", "legend.frameon": False, "svg.hashsalt": "edgelab",
        "font.family": "DejaVu Sans", "text.parse_math": False,
    })


def frame(title, subtitle, source, figsize=(10, 5.6)):
    fig = plt.figure(figsize=figsize)
    fig.text(0.035, 0.955, title, fontsize=19, fontweight="bold", color=TEXT, va="top")
    fig.text(0.035, 0.885, subtitle, fontsize=11.5, color=MUTED, va="top")
    fig.text(0.035, 0.025, f"Source: {source}", fontsize=8.5, color="#6f8a7d", va="bottom")
    fig.text(0.965, 0.025, "Slamani (2026) · CC BY 4.0", fontsize=8.5, color="#6f8a7d", va="bottom", ha="right")
    return fig


def save_png(fig, path: Path):
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=128, metadata={"Software": None})
    plt.close(fig)
    path.write_bytes(buf.getvalue())


def pct(v, nd=1, sign=True):
    s = f"{100 * v:+.{nd}f}%" if sign else f"{100 * v:.{nd}f}%"
    return s.replace("-", "−")


def fig_models(out: Path):
    d = pd.read_csv(P3 / "c3_1X2_top5_models.csv")
    d = d[d.model != "MARKET"].sort_values("dLL")
    names = {"elo": "Elo ratings", "pi": "pi-ratings", "elo_pi": "Elo + pi (ordered logit)", "dc": "Dixon–Coles goals",
             "lr": "Logistic regression", "lgbm": "LightGBM", "ens": "Ensemble of all"}
    fig = frame("Every model loses to the closing line",
                "Extra log loss per match versus the margin-free Pinnacle closing odds (lower is better; 0 = the market)",
                "research/phase3/results/c3_1X2_top5_models.csv · top-5 leagues, 2012/13–2023/24")
    ax = fig.add_axes([0.25, 0.14, 0.68, 0.68])
    y = np.arange(len(d))
    ax.barh(y, d.dLL, height=0.56, color=RED, zorder=2)
    ax.errorbar(d.dLL, y, xerr=[d.dLL - d.dLL_lo, d.dLL_hi - d.dLL], fmt="none", ecolor=TEXT, elinewidth=1.4,
                capsize=4, zorder=3)
    for yi, v, hi in zip(y, d.dLL, d.dLL_hi):
        ax.text(hi + 0.0006, yi, f"+{v:.4f}", va="center", fontsize=11, color=TEXT)
    ax.set_yticks(y, [names[m] for m in d.model], fontsize=12, color=TEXT)
    ax.axvline(0, color=GREEN, lw=3, zorder=4)
    ax.text(0.0003, len(d) - 0.35, "the market", color=GREEN, fontsize=11, fontweight="bold", va="bottom")
    ax.set_xlim(-0.004, 0.029)
    ax.set_ylim(-0.6, len(d) - 0.1)
    ax.axvspan(-0.004, 0, color=GREEN, alpha=0.08, lw=0)
    ax.text(-0.002, -0.45, "beats the\nmarket:\nnobody", color=GREEN, fontsize=9.5, ha="center", va="bottom")
    ax.set_xlabel("log-loss gap, model − market (nats per match) · bars show 95% CI")
    ax.grid(axis="y", visible=False)
    save_png(fig, out / "fig_models_vs_market.png")


def fig_disagree(out: Path):
    d = pd.read_csv(P3 / "c4_clv.csv")
    d = d[(d.market == "1X2") & (d.price == "pinnacle_pre") & (d.model != "ALL_OUTCOMES")]
    fig = frame("The bigger your model's 'edge', the worse your price",
                "Bets where the model's probability beats the market's by at least the threshold: mean closing-line value",
                "research/phase3/results/c4_clv.csv · 1X2, Pinnacle pre-closing prices, development seasons")
    ax = fig.add_axes([0.09, 0.14, 0.72, 0.68])
    names = {"elo_pi": "Elo + pi", "dc": "Dixon–Coles", "lgbm": "LightGBM", "ens": "Ensemble"}
    for m, g in d.groupby("model"):
        g = g.sort_values("threshold")
        x = 100 * g.threshold
        if m == "ens":
            ax.fill_between(x, 100 * g.clv_lo, 100 * g.clv_hi, color=RED, alpha=0.25, lw=0, zorder=2)
            ax.plot(x, 100 * g.mean_fair_clv, color=RED, lw=3, marker="o", ms=8, zorder=3)
        else:
            ax.plot(x, 100 * g.mean_fair_clv, color=CHALK, lw=1.6, marker="o", ms=5, alpha=0.75, zorder=2)
        last = g.iloc[-1]
        ax.text(100 * last.threshold + 0.25, 100 * last.mean_fair_clv, names[m], va="center", fontsize=11,
                color=RED_TEXT if m == "ens" else CHALK, fontweight="bold" if m == "ens" else "normal")
    ax.axhline(0, color=GREEN, lw=2.5)
    ax.text(0, 0.25, "break-even against the closing line", color=GREEN, fontsize=10.5, fontweight="bold")
    ax.set_xlim(-0.4, 10.4)
    ax.set_ylim(-5.5, 1.2)
    ax.set_xticks([0, 2, 5, 10], ["any edge", "≥ 2 pts", "≥ 5 pts", "≥ 10 pts"])
    ax.set_xlabel("model probability minus market probability (percentage points)")
    ax.set_ylabel("closing-line value (%)")
    save_png(fig, out / "fig_model_disagrees.png")


def fig_profit_lies(out: Path):
    a = pd.read_csv(P4 / "s3_all_variants.csv").dropna(subset=["clv"])
    r = json.loads((HO / "results.json").read_text(encoding="utf-8"))["results"]
    fig = frame("Profit lies. Closing-line value tells the truth.",
                "Every development strategy variant (dots, size ∝ bets) and the two holdout betting tests (95% CIs)",
                "research/phase4/results/s3_all_variants.csv, holdout/results.json")
    ax = fig.add_axes([0.09, 0.14, 0.86, 0.68])
    ax.add_patch(plt.Rectangle((-6, 0), 6, 25, color=YELLOW, alpha=0.10, lw=0, zorder=1))
    ax.text(-5.8, 22.5, "THE TRAP: in profit, but beaten by the closing line", color=YELLOW, fontsize=11,
            fontweight="bold", va="top")
    ax.scatter(100 * a.clv, 100 * a.roi, s=np.clip(np.sqrt(a.n_bets) * 0.9, 6, 80), color=CHALK, alpha=0.45,
               edgecolor="none", zorder=2)
    for t, col, mk, lab, dx, dy in (("test2", RED, "s", "Test 2", -2.7, 5.8), ("test3", GREEN, "D", "Test 3", 0.35, -6.0)):
        s = r[t]["summary"]
        ax.errorbar(100 * s["clv"], 100 * s["roi"], xerr=[[100 * (s["clv"] - s["clv_lo"])], [100 * (s["clv_hi"] - s["clv"])]],
                    yerr=[[100 * (s["roi"] - s["roi_lo"])], [100 * (s["roi_hi"] - s["roi"])]], fmt=mk, color=col, ms=11,
                    lw=2, capsize=4, zorder=4, mec=BG, mew=1.5)
        ax.text(100 * s["clv"] + dx, 100 * s["roi"] + dy, f"{lab}: ROI {pct(s['roi'])}, CLV {pct(s['clv'])}",
                color=RED_TEXT if t == "test2" else GREEN, fontsize=11.5, fontweight="bold",
                ha="left", zorder=5, bbox=dict(facecolor=BG, edgecolor="none", alpha=0.75, pad=2))
    ax.axhline(0, color=MUTED, lw=1)
    ax.axvline(0, color=MUTED, lw=1)
    ax.plot([-6, 6], [-6, 6], color=MUTED, lw=1, ls="--")
    ax.text(4.2, 5.6, "ROI = CLV", color=MUTED, fontsize=9.5, rotation=10)
    ax.set_xlim(-6, 6)
    ax.set_ylim(-25, 25)
    ax.set_xlabel("closing-line value (%)  →  the real signal")
    ax.set_ylabel("return on investment (%)  →  mostly noise")
    save_png(fig, out / "fig_profit_lies.png")


def fig_favourites(out: Path):
    e = pd.read_csv(P3 / "c6_e7_low_odds.csv")
    e = e[e["filter"] == "all"]
    bands = ["1.10-1.20", "1.20-1.30"]
    fig = frame("The 'safe favourite' trap",
                "Favourites priced 1.10–1.30 win most of the time, but not often enough to pay",
                "research/phase3/results/c6_e7_low_odds.csv · development seasons")
    ax1 = fig.add_axes([0.13, 0.14, 0.35, 0.62])
    ax2 = fig.add_axes([0.60, 0.14, 0.36, 0.62])
    pc = e[e.price == "o_pc"].set_index("range")
    y = np.arange(len(bands))[::-1]
    for yi, b in zip(y, bands):
        w, be = 100 * pc.loc[b, "win_rate"], 100 * pc.loc[b, "breakeven"]
        ax1.plot([w, be], [yi, yi], color=MUTED, lw=2, zorder=1)
        ax1.scatter([w], [yi], s=140, color=CHALK, zorder=3)
        ax1.scatter([be], [yi], s=200, marker="|", color=YELLOW, linewidths=3.5, zorder=3)
        ax1.text(w, yi + 0.2, f"won {w:.0f}%", ha="center", fontsize=11, color=TEXT)
        ax1.text(be, yi - 0.3, f"needed {be:.0f}%", ha="center", fontsize=11, color=YELLOW)
    ax1.set_yticks(y, [b.replace("-", "–") for b in bands], color=TEXT, fontsize=12)
    ax1.set_xlim(72, 90)
    ax1.set_ylim(-0.7, 1.6)
    ax1.set_xlabel("win rate (%) · Pinnacle closing odds")
    ax1.set_title("They win…", loc="left")
    w = 0.36
    for k, (p, col, lab) in enumerate((("o_pc", RED, "Pinnacle closing"), ("o_ac", "#f19a93", "market-average closing"))):
        g = e[e.price == p].set_index("range").loc[bands]
        xs = np.arange(len(bands)) + (k - 0.5) * w
        ax2.bar(xs, 100 * g.roi, width=w * 0.92, color=col, zorder=2)
        ax2.errorbar(xs, 100 * g.roi, yerr=[100 * (g.roi - g.roi_lo), 100 * (g.roi_hi - g.roi)], fmt="none", ecolor=TEXT,
                     elinewidth=1.2, capsize=3, zorder=3)
        for xi, v, lo in zip(xs, g.roi, g.roi_lo):
            ax2.text(xi, 100 * lo - 0.6, pct(v), ha="center", va="top", fontsize=10.5, color=TEXT, fontweight="bold")
        ax2.bar([0], [0], width=0, color=col, label=f"at {lab} odds")
    ax2.legend(loc="upper right", fontsize=10, labelcolor=TEXT, handlelength=1.2)
    ax2.axhline(0, color=GREEN, lw=2.5)
    ax2.set_xticks(range(len(bands)), [b.replace("-", "–") for b in bands], color=TEXT)
    ax2.set_ylim(-14.5, 7.5)
    ax2.set_ylabel("return on investment (%)")
    ax2.set_title("…and still lose money", loc="left")
    ax2.grid(axis="x", visible=False)
    save_png(fig, out / "fig_favourite_trap.png")


def fig_margin(out: Path):
    d = pd.read_csv(P3 / "c4_clv.csv")
    d = d[d.model == "ALL_OUTCOMES"]
    lab = {("1X2", "pinnacle_pre"): "Match result · sharpest bookmaker", ("1X2", "avg_pre"): "Match result · average bookmaker",
           ("OU25", "pinnacle_pre"): "Over/under 2.5 · sharpest bookmaker", ("OU25", "avg_pre"): "Over/under 2.5 · average bookmaker"}
    d = d.assign(label=[lab[(m, p)] for m, p in zip(d.market, d.price)]).sort_values("roi_pre", ascending=False)
    fig = frame("The bookmaker's margin: bet on everything, lose a slice",
                "Return from backing every outcome of every match at pre-closing prices (development seasons)",
                "research/phase3/results/c4_clv.csv (ALL_OUTCOMES rows)", figsize=(10, 4.6))
    ax = fig.add_axes([0.33, 0.16, 0.6, 0.6])
    y = np.arange(len(d))[::-1]
    ax.barh(y, 100 * d.roi_pre, height=0.55, color=RED, zorder=2)
    for yi, v, n in zip(y, d.roi_pre, d.n_bets):
        ax.text(100 * v - 0.12, yi, f"{pct(v)}  ({n:,} bets)", ha="right", va="center", fontsize=11, color=TEXT)
    ax.set_yticks(y, d.label, color=TEXT, fontsize=11.5)
    ax.axvline(0, color=GREEN, lw=2.5)
    ax.set_xlim(-9.5, 0.6)
    ax.set_xlabel("return on investment (%)")
    ax.grid(axis="y", visible=False)
    save_png(fig, out / "fig_margin.png")


def fig_bankroll(out: Path, n: N):
    q = pd.read_csv(DATA / "fan_quantiles.csv.gz")
    a = pd.read_csv(DATA / "actual_paths.csv")
    q = q[(q.test == "test3") & (q["mode"] == "bootstrap")]
    a = a[a.test == "test3"]
    fig = frame("The house always wins: $5 on $30 goes bust",
                f"Test 3, the only strategy that beat the closing line (CLV {n.HoThreeCLV}), staked two ways",
                "paper/generated/data/fan_quantiles.csv.gz, actual_paths.csv · bands: 50% and 90% of 2,000 bootstrap runs")
    axes = [fig.add_axes([0.08, 0.14, 0.40, 0.64]), fig.add_axes([0.56, 0.14, 0.40, 0.64])]
    for ax, stake, col, xmax, ttl in ((axes[0], 5.0, RED, 150, f"{n.CfgStake} per bet ({n.CfgStakePct})"),
                                      (axes[1], 0.3, GREEN, 1373, "1% of the bankroll per bet")):
        g = q[q.stake == stake]
        ax.fill_between(g.bet, g.q05, g.q95, color=col, alpha=0.16, lw=0)
        ax.fill_between(g.bet, g.q25, g.q75, color=col, alpha=0.32, lw=0)
        p = a[a.stake == stake]
        ax.plot(p.bet, p.bankroll, color=col, lw=2.6)
        ax.axhline(30, color=MUTED, lw=1, ls="--")
        ax.set_xlim(0, xmax)
        ax.set_ylim(0, 75)
        ax.set_title(ttl, loc="left", color=RED_TEXT if stake == 5 else GREEN)
        ax.set_xlabel("bets placed")
    axes[0].set_ylabel("bankroll ($)")
    pb = a[(a.stake == 5.0)]
    bust = int(n.PathThreeFiveRuinAt)  # pre-registered runner's ruin point (bankroll below one stake)
    axes[0].annotate(f"BUST after {bust} bets", xy=(bust, float(pb[pb.bet == bust].bankroll.iloc[0])), xytext=(34, 54),
                     color=RED_TEXT, fontsize=12, fontweight="bold",
                     arrowprops=dict(arrowstyle="->", color=RED_TEXT, lw=1.5))
    axes[0].text(60, 6, f"{n.MCThreeFiveBootRuin} of the pre-registered\nMonte Carlo runs go bust", color=TEXT, fontsize=11)
    p1 = a[a.stake == 0.3]
    axes[1].text(1373, float(p1.bankroll.iloc[-1]) + 4, f"ends at ${p1.bankroll.iloc[-1]:.2f}", ha="right",
                 color=GREEN, fontsize=12, fontweight="bold")
    axes[1].text(40, 6, f"{n.MCThreeOneBootRuin} of Monte Carlo runs go bust", color=TEXT, fontsize=11)
    axes[0].text(150, 32, "start: $30", color=MUTED, fontsize=9.5, ha="right")
    save_png(fig, out / "fig_house_always_wins.png")


def fig_one_book(out: Path):
    x = pd.read_csv(DATA / "holdout_exploratory.csv", dtype={"key": str})
    x = x[x.test == "C-SOFT"]
    from pcommon import BOOK_NAMES
    b = x[(x.by == "price_book") & (x.n >= 20)].sort_values("n")
    other = x[(x.by == "subset") & (x.key == "excluding 1xBet")].iloc[0]
    fig = frame("The one goal that went to VAR",
                "Test 3's closing-line value by the bookmaker whose price was taken (exploratory, after the holdout)",
                "paper/generated/data/holdout_exploratory.csv · bookmakers with ≥ 20 bets; bars show 95% CIs")
    ax = fig.add_axes([0.25, 0.14, 0.68, 0.66])
    labels = [f"{BOOK_NAMES[k].replace(chr(92), '')}  ({n})" for k, n in zip(b.key, b.n)] + \
             [f"All except 1xBet  ({int(other.n)})"]
    vals = list(b.clv) + [other.clv]
    lo = list(b.clv_lo) + [other.clv_lo]
    hi = list(b.clv_hi) + [other.clv_hi]
    cols = [YELLOW if k == "1xbet" else CHALK for k in b.key] + [GREEN]
    y = np.arange(len(vals))
    y[-1] = -1
    ax.barh(y, 100 * np.array(vals), height=0.6, color=cols, zorder=2)
    ax.errorbar(100 * np.array(vals), y, xerr=[100 * (np.array(vals) - lo), 100 * (np.array(hi) - vals)], fmt="none",
                ecolor=TEXT, elinewidth=1.2, capsize=3, zorder=3)
    ax.set_yticks(y, labels, color=TEXT, fontsize=11)
    ax.axvline(0, color=MUTED, lw=1.5)
    ax.axhline(-0.5, color=GRID, lw=1.5)
    i1 = list(b.key).index("1xbet")
    ax.text(100 * hi[i1] + 0.15, y[i1], f"{pct(vals[i1])} · quoted only in 2024/25", va="center", color=YELLOW,
            fontsize=11.5, fontweight="bold")
    ax.text(100 * hi[-1] + 0.15, -1, f"{pct(vals[-1])} · CI includes zero", va="center", color=GREEN, fontsize=11.5,
            fontweight="bold")
    ax.set_xlim(-5, 7)
    ax.set_xlabel("closing-line value (%)")
    ax.grid(axis="y", visible=False)
    save_png(fig, out / "fig_one_bookmaker.png")


# ------------------------------------------------------------------------------------------------ README + main
def render_readme(template: str | None = None) -> str:
    tpl = template if template is not None else TEMPLATE.read_text(encoding="utf-8")
    nums = numbers()
    missing = sorted(set(re.findall(r"\{\{([A-Za-z]+)\}\}", tpl)) - set(nums))
    if missing:
        raise KeyError(f"README template uses undefined numbers: {missing}")
    body = re.sub(r"\{\{([A-Za-z]+)\}\}", lambda m: tex2txt(nums[m.group(1)]["text"]), tpl)
    head = "<!-- AUTO-GENERATED from paper/readme/README.template.md by paper/scripts/make_showcase.py. Do not edit. -->\n"
    return head + body


def svg_to_png(svg: str, path: Path, w: int, h: int):
    import pymupdf
    doc = pymupdf.open(stream=svg.encode("utf-8"), filetype="svg")
    pix = doc[0].get_pixmap(matrix=pymupdf.Matrix(w / doc[0].rect.width, h / doc[0].rect.height), alpha=False)
    path.write_bytes(pix.tobytes("png"))


def build(out_assets: Path, out_readme: Path):
    out_assets.mkdir(parents=True, exist_ok=True)
    n = N()
    style()
    for name, svg in (("hero.svg", hero_svg(n)), ("scoreboard.svg", scoreboard_svg(n)),
                      ("social-preview.svg", social_svg(n))):
        (out_assets / name).write_text(svg, encoding="utf-8", newline="\n")
    svg_to_png(social_svg(n), out_assets / "social-preview.png", 1280, 640)
    fig_models(out_assets)
    fig_disagree(out_assets)
    fig_profit_lies(out_assets)
    fig_favourites(out_assets)
    fig_margin(out_assets)
    fig_bankroll(out_assets, n)
    fig_one_book(out_assets)
    out_readme.write_text(render_readme(), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    build(ASSETS, README)
    print("assets:", ", ".join(sorted(p.name for p in ASSETS.iterdir())))
    sys.exit(0)
