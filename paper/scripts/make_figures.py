"""Generate every figure of the paper (paper/figures/*.pdf + .png) from committed result files."""
from __future__ import annotations

import json
import os
import subprocess

import numpy as np
import pandas as pd

from pcommon import BOOK_NAMES, C, DATA, HO, HO_BETS, LEAGUE_NAMES, P4, ROOT, save, season_label, style

plt = style()
ORDER = ["E0", "SP1", "I1", "D1", "F1", "E1", "N1", "P1"]


def f_coverage():
    c = pd.read_csv(DATA / "coverage_league_season.csv", dtype={"season": str})
    c = c[c.season <= "2526"]
    seasons = sorted(c.season.unique())
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 2.9), gridspec_kw={"width_ratios": [1.6, 1]})
    M = np.full((len(ORDER), len(seasons)), np.nan)
    for i, lg in enumerate(ORDER):
        for j, s in enumerate(seasons):
            r = c[(c.league == lg) & (c.season == s)]
            if len(r):
                M[i, j] = r.pinnacle_close.iloc[0] / r.matches.iloc[0]
    ax = axes[0]
    im = ax.imshow(M, aspect="auto", cmap="Blues", vmin=0, vmax=1)
    ax.set_yticks(range(len(ORDER)), [LEAGUE_NAMES[x] for x in ORDER])
    ax.set_xticks(range(0, len(seasons), 3), [season_label(s) for s in seasons[::3]], rotation=45, ha="right")
    ax.axvline(seasons.index("1213") - 0.5, color=C["orange"], lw=1.2)
    ax.axvline(seasons.index("2425") - 0.5, color=C["red"], lw=1.2)
    ax.text(seasons.index("1213") + 0.2, 7.3, "development evaluation", color="white", fontsize=6.5)
    ax.text(seasons.index("2425") - 0.4, 7.3, "holdout", color="white", fontsize=6.5, ha="right")
    ax.set_title("Share of matches with Pinnacle closing 1X2 odds")
    ax.grid(False)
    fig.colorbar(im, ax=ax, fraction=0.03, pad=0.02)
    b = pd.read_csv(DATA / "books_share_by_season.csv", dtype={"season": str}).set_index("season")
    b = b[b.index <= "2526"]
    n_books = (b > 0.5).sum(axis=1)
    ax = axes[1]
    ax.bar(range(len(b)), n_books, color=C["sky"])
    ax.set_xticks(range(0, len(b), 3), [season_label(s) for s in b.index[::3]], rotation=45, ha="right")
    ax.set_ylabel("books quoting >50% of matches")
    ax.set_title("Pre-closing 1X2 bookmaker set")
    fig.tight_layout()
    save(fig, "fig_coverage")


def f_reliability():
    r = pd.read_csv(DATA / "dev_reliability_1x2_top5.csv")
    fig, axes = plt.subplots(1, 3, figsize=(7.2, 2.5), sharey=True)
    cols = {"market": C["black"], "ens": C["blue"], "elo_pi": C["orange"], "lgbm": C["green"]}
    lab = {"market": "Market (closing)", "ens": "Ensemble", "elo_pi": "Elo + pi", "lgbm": "LightGBM"}
    for ax, oc, t in zip(axes, ["H", "D", "A"], ["Home win", "Draw", "Away win"]):
        for m, col in cols.items():
            g = r[(r.model == m) & (r.outcome == oc) & (r.n >= 50)]
            ax.errorbar(g.mean_pred, g.obs_freq, yerr=1.96 * g.se, color=col, marker="o", ms=2.5, lw=1, capsize=1.5,
                        label=lab[m])
        ax.plot([0, 1], [0, 1], color=C["grey"], ls="--", lw=0.7)
        ax.set_xlim(0, 0.9)
        ax.set_ylim(0, 0.9)
        ax.set_title(t)
        ax.set_xlabel("forecast probability")
    axes[0].set_ylabel("observed frequency")
    axes[0].legend(loc="upper left", frameon=False)
    fig.tight_layout()
    save(fig, "fig_reliability")


def f_dll():
    d = pd.read_csv(DATA / "dev_dll_by_group.csv", dtype={"key": str})
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 2.7), gridspec_kw={"width_ratios": [2, 1]})
    cols = {"ens": C["blue"], "elo_pi": C["orange"], "dc": C["purple"], "lgbm": C["green"]}
    lab = {"ens": "Ensemble", "elo_pi": "Elo + pi", "dc": "Dixon–Coles", "lgbm": "LightGBM"}
    for k, (m, col) in enumerate(cols.items()):
        g = d[(d.model == m) & (d.by == "season")].sort_values("key")
        x = np.arange(len(g)) + (k - 1.5) * 0.17
        axes[0].errorbar(x, g.dLL, yerr=[g.dLL - g.lo, g.hi - g.dLL], fmt="o", ms=2.5, color=col, lw=0.9, capsize=1.2, label=lab[m])
        g = d[(d.model == m) & (d.by == "league")].set_index("key").reindex(["E0", "SP1", "I1", "D1", "F1"])
        x = np.arange(len(g)) + (k - 1.5) * 0.17
        axes[1].errorbar(x, g.dLL, yerr=[g.dLL - g.lo, g.hi - g.dLL], fmt="o", ms=2.5, color=col, lw=0.9, capsize=1.2)
    seasons = sorted(d[d.by == "season"].key.unique())
    axes[0].set_xticks(range(len(seasons)), [season_label(s) for s in seasons], rotation=45, ha="right")
    axes[1].set_xticks(range(5), ["ENG", "ESP", "ITA", "GER", "FRA"])
    for ax in axes:
        ax.axhline(0, color=C["black"], lw=0.7)
        ax.set_ylabel("log loss: model $-$ market (nats/match)")
    axes[0].set_title("By season (top 5, development)")
    axes[1].set_title("By league")
    axes[0].legend(ncol=4, loc="upper center", frameon=False, fontsize=7)
    axes[0].set_ylim(-0.005, 0.05)
    axes[1].set_ylim(-0.005, 0.05)
    fig.tight_layout()
    save(fig, "fig_dll")


def f_clv_dist():
    p = pd.read_csv(DATA / "dev_placebo_per_bet.csv.gz")
    if HO_BETS is None:   # bet tables not regenerated: keep the committed figure (see rebuild_bet_tables.py)
        print("skip fig_clv_dist: holdout bet tables not available")
        return
    ho = {"H-DISAGREE": pd.read_csv(HO_BETS / "test2_bets.csv"), "C-SOFT": pd.read_csv(HO_BETS / "test3_bets.csv")}
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.0))
    bins = np.linspace(-0.3, 0.3, 61)
    for ax, s in zip(axes, ["H-DISAGREE", "C-SOFT"]):
        a = p[(p.strategy == s) & (p.set == "strategy")].fair_clv
        r = p[(p.strategy == s) & (p.set == "random_outcome")].fair_clv
        h = ho[s].fair_clv
        ax.hist(r.clip(-0.3, 0.3), bins=bins, density=True, histtype="stepfilled", alpha=0.35, color=C["grey"],
                label="placebo: random outcome (development)")
        ax.hist(a.clip(-0.3, 0.3), bins=bins, density=True, histtype="step", lw=1.3, color=C["blue"],
                label="strategy, development")
        ax.hist(h.clip(-0.3, 0.3), bins=bins, density=True, histtype="step", lw=1.3, color=C["red"],
                label="strategy, holdout")
        ax.axvline(0, color=C["black"], lw=0.7)
        ax.set_title(f"{s}: per-bet fair CLV")
        ax.set_xlabel("fair CLV = price $\\times p^{close}$ $-$ 1")
        ax.set_ylim(0, ax.get_ylim()[1] * 1.45)
        ax.text(0.02, 0.97, f"means:\nplacebo {100 * r.mean():+.1f}%\ndevelopment {100 * a.mean():+.1f}%\n"
                f"holdout {100 * h.mean():+.1f}%", transform=ax.transAxes, va="top", fontsize=6.5)
    axes[0].set_ylabel("density")
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=3, frameon=False, fontsize=7)
    fig.tight_layout(rect=(0, 0.08, 1, 1))
    save(fig, "fig_clv_dist")


def f_roi_clv():
    a = pd.read_csv(P4 / "s3_all_variants.csv").dropna(subset=["clv"])
    a["family"] = a.strategy.str.split("|").str[0]
    r = json.loads((HO / "results.json").read_text())["results"]
    fig, ax = plt.subplots(figsize=(4.6, 3.4))
    cols = {"C4": C["grey"], "E6": C["orange"], "E7": C["purple"], "S2": C["blue"]}
    lab = {"C4": "C4 model value", "E6": "E6 disagreement", "E7": "E7 low odds", "S2": "S2 consensus deviation"}
    for f, g in a.groupby("family"):
        ax.scatter(100 * g.clv, 100 * g.roi, s=np.clip(np.sqrt(g.n_bets), 3, 60), color=cols[f], alpha=0.6,
                   edgecolor="none", label=lab[f])
    for t, mk, lb in (("test2", "s", "holdout test 2"), ("test3", "D", "holdout test 3")):
        s = r[t]["summary"]
        ax.errorbar(100 * s["clv"], 100 * s["roi"], xerr=[[100 * (s["clv"] - s["clv_lo"])], [100 * (s["clv_hi"] - s["clv"])]],
                    yerr=[[100 * (s["roi"] - s["roi_lo"])], [100 * (s["roi_hi"] - s["roi"])]], fmt=mk, color=C["red"],
                    ms=5, lw=1, capsize=2, label=lb)
    lim = [-6, 6]
    ax.plot(lim, lim, color=C["black"], lw=0.7, ls="--")
    ax.text(3.2, 4.5, "ROI = CLV", fontsize=7, rotation=35)
    ax.axhline(0, color=C["grey"], lw=0.5)
    ax.axvline(0, color=C["grey"], lw=0.5)
    ax.set_xlim(-6, 6)
    ax.set_ylim(-25, 25)
    ax.set_xlabel("mean fair CLV (%)")
    ax.set_ylabel("flat-stake ROI (%)")
    ax.set_title("Development variants (marker area $\\propto$ bets) and holdout tests")
    ax.legend(frameon=False, fontsize=6.5, loc="lower right")
    fig.tight_layout()
    save(fig, "fig_roi_clv")


def f_test3():
    x = pd.read_csv(DATA / "holdout_exploratory.csv", dtype={"key": str})
    x = x[x.test == "C-SOFT"]
    dv = pd.read_csv(DATA / "dev_csoft_by_book.csv")
    fig, axes = plt.subplots(1, 3, figsize=(7.2, 2.8), gridspec_kw={"width_ratios": [1.5, 1, 1]})
    g = x[(x.by == "price_book") & (x.n >= 20)].sort_values("n")
    y = np.arange(len(g))
    axes[0].errorbar(100 * g.clv, y, xerr=[100 * (g.clv - g.clv_lo), 100 * (g.clv_hi - g.clv)], fmt="o", color=C["red"],
                     ms=3, capsize=1.5, label="holdout")
    dvi = dv.set_index("key")
    for i, k in enumerate(g.key):
        if k in dvi.index:
            axes[0].errorbar(100 * dvi.loc[k, "clv"], i + 0.25, xerr=[[100 * (dvi.loc[k, "clv"] - dvi.loc[k, "clv_lo"])],
                             [100 * (dvi.loc[k, "clv_hi"] - dvi.loc[k, "clv"])]], fmt="s", color=C["blue"], ms=2.5, capsize=1.5,
                             label="development" if i == 0 or k == "bet365" else None)
    axes[0].set_yticks(y, [f"{BOOK_NAMES[k].replace(chr(92), '')} ({n})" for k, n in zip(g.key, g.n)])
    axes[0].set_title("By bookmaker (n bets)")
    h, l_ = axes[0].get_legend_handles_labels()
    axes[0].legend(h[:2], l_[:2], frameon=False, fontsize=6.5, loc="center right")
    g = x[x.by == "season"].sort_values("key")
    axes[1].errorbar([0, 1], 100 * g.clv, yerr=[100 * (g.clv - g.clv_lo), 100 * (g.clv_hi - g.clv)], fmt="o", color=C["red"],
                     ms=4, capsize=2)
    axes[1].set_xticks([0, 1], [f"{season_label(k)}\n(n={n})" for k, n in zip(g.key, g.n)])
    axes[1].set_xlim(-0.5, 1.5)
    axes[1].set_title("By season")
    g = x[x.by == "quarter"].sort_values("key")
    axes[2].errorbar(range(len(g)), 100 * g.clv, yerr=[100 * (g.clv - g.clv_lo), 100 * (g.clv_hi - g.clv)], fmt="o",
                     color=C["red"], ms=3, capsize=1.5)
    axes[2].set_xticks(range(len(g)), [k.replace("20", "", 1) for k in g.key], rotation=60)
    axes[2].axvline(5.5, color=C["grey"], ls=":", lw=1)
    axes[2].text(5.6, 3.2, "Pinnacle\nstops", fontsize=6)
    axes[2].set_title("By quarter")
    for ax in axes:
        (ax.axvline if ax is axes[0] else ax.axhline)(0, color=C["black"], lw=0.7)
    axes[0].set_xlabel("fair CLV (%)")
    axes[1].set_ylabel("fair CLV (%)")
    fig.tight_layout()
    save(fig, "fig_test3")


def f_bankroll():
    q = pd.read_csv(DATA / "fan_quantiles.csv.gz")
    a = pd.read_csv(DATA / "actual_paths.csv")
    fig, axes = plt.subplots(2, 2, figsize=(7.2, 4.6), sharex="row")
    for i, (t, lab) in enumerate((("test3", "Test 3 (C-SOFT, 1,373 bets)"), ("test2", "Test 2 (H-DISAGREE, 352 bets)"))):
        for j, stake in enumerate((5.0, 0.30)):
            ax = axes[i, j]
            for mode, col in (("bootstrap", C["blue"]), ("market", C["orange"])):
                g = q[(q.test == t) & (q.stake == stake) & (q["mode"] == mode)]
                ax.fill_between(g.bet, g.q05, g.q95, color=col, alpha=0.15, lw=0)
                ax.fill_between(g.bet, g.q25, g.q75, color=col, alpha=0.3, lw=0)
                ax.plot(g.bet, g.q50, color=col, lw=1, label=f"Monte Carlo ({mode}) median, 50/90% bands")
            g = a[(a.test == t) & (a.stake == stake)]
            ax.plot(g.bet, g.bankroll, color=C["black"], lw=1.2, label="realised (holdout order)")
            ax.axhline(30, color=C["grey"], lw=0.6, ls="--")
            ax.set_title(f"{lab.split(' (')[0]}: {'\\$5 (16.7%)' if stake == 5 else '\\$0.30 (1%)'} per bet")
            ax.set_ylim(0, 120 if stake == 5 else 65)
            if stake == 5:
                ax.set_xlim(0, 150)
        axes[i, 0].set_ylabel("bankroll (\\$)")
    axes[1, 0].set_xlabel("bets placed")
    axes[1, 1].set_xlabel("bets placed")
    axes[0, 1].legend(frameon=False, fontsize=6.5, loc="lower left")
    fig.tight_layout()
    save(fig, "fig_bankroll")


def f_power():
    p = pd.read_csv(DATA / "power_curves.csv")
    r = json.loads((HO / "results.json").read_text())["results"]
    fig, axes = plt.subplots(1, 3, figsize=(7.2, 2.4))
    spec = [("test1_b", "Test 1: model weight $b$", 1, r["test1"]["b"]),
            ("test2_clv", "Test 2: fair CLV (%)", 100, r["test2"]["clv_test"]["mean"]),
            ("test3_clv", "Test 3: fair CLV (%)", 100, r["test3"]["clv_test"]["mean"])]
    for ax, (k, t, sc, est) in zip(axes, spec):
        for alpha, ls in (("alpha = 0.05", "-"), ("Holm first step (alpha/3)", "--")):
            g = p[(p.test == k) & (p.alpha == alpha)]
            ax.plot(sc * g.effect, g.power, ls=ls, color=C["blue"], label=alpha.replace("alpha", "$\\alpha$"))
        if k.endswith("roi") is False and k != "test1_b":
            g = p[(p.test == k.replace("clv", "roi")) & (p.alpha == "alpha = 0.05")]
        ax.axhline(0.8, color=C["grey"], lw=0.6, ls=":")
        if est > 0:
            ax.axvline(sc * est, color=C["red"], lw=0.9)
            ax.text(sc * est, 0.05, " estimate", color=C["red"], fontsize=6.5)
        ax.set_title(t)
        ax.set_ylim(0, 1)
        ax.set_xlabel("true effect")
    axes[0].set_ylabel("power")
    axes[0].legend(frameon=False, fontsize=6.5, loc="lower right")
    fig.tight_layout()
    save(fig, "fig_power")
    n = pd.read_csv(DATA / "bets_needed.csv")
    fig, ax = plt.subplots(figsize=(4.2, 2.6))
    for odds, col in zip((1.5, 2.0, 2.6, 4.0), (C["green"], C["blue"], C["orange"], C["red"])):
        g = n[n.odds == odds]
        ax.plot(100 * g.edge, g.n_roi, marker="o", ms=3, color=col, label=f"ROI test, odds {odds:.1f}")
    g = n[n.odds == 2.6]
    ax.plot(100 * g.edge, g.n_clv, marker="s", ms=3, color=C["black"], ls="--", label="CLV test (holdout SD)")
    ax.set_yscale("log")
    ax.set_xlabel("true edge (%)")
    ax.set_ylabel("bets needed (80% power)")
    ax.set_title("Detecting an edge: profit vs closing-line value")
    ax.legend(frameon=False, fontsize=6.5, loc="upper left", bbox_to_anchor=(1.01, 1.0))
    fig.tight_layout()
    save(fig, "fig_bets_needed")


def f_kelly():
    th = json.loads((DATA / "theory.json").read_text())
    fig, ax = plt.subplots(figsize=(4.4, 2.7))
    for k, col, lab in (("test3_holdout", C["red"], "C-SOFT holdout bets"), ("C-SOFT_dev", C["blue"], "C-SOFT development bets"),
                        ("test2_holdout", C["grey"], "H-DISAGREE holdout bets")):
        g = th[k]["growth_per_bet"]
        f = np.array([float(x) for x in g])
        v = np.array(list(g.values()))
        m = f <= 0.06
        ax.plot(100 * f[m], 1e4 * v[m], color=col, label=lab)
    for x, t in ((1, "1%"), (2, "2%")):
        ax.axvline(x, color=C["grey"], ls=":", lw=0.8)
        ax.text(x + 0.05, 1.0, t, fontsize=6.5)
    ax.axhline(0, color=C["black"], lw=0.6)
    ax.set_ylim(-10, 1.5)
    ax.set_xlim(-0.2, 7.6)
    ax.set_xlabel("stake as % of bankroll")
    ax.set_ylabel("expected log growth per bet ($\\times 10^{-4}$)")
    ax.set_title("Growth if the closing line is right (\\$5 = 16.7%: off scale)")
    ax.legend(frameon=True, framealpha=0.95, edgecolor="none", fontsize=6.5, loc="upper right")
    fig.tight_layout()
    save(fig, "fig_kelly")


def f_timeline():
    ev = [("31352b6", "Phase 3 results\n(development)"), ("da935b8", "Strategy search,\nbacktester"),
          ("5c56de1", "Code frozen\n(SHA-256 table)"), ("550ac31", "Pre-registration"),
          ("1b8c122", "Test 3 activated\n(user decision)"), ("064f916", "Amendment 1"), ("778f495", "Unlock"),
          ("2b4d8b3", "Outputs committed"), ("80b0cea", "Re-locked")]
    env = {**os.environ, "TZ": "UTC"}
    ts = [pd.Timestamp(subprocess.run(["git", "show", "-s", "--format=%cI", h], cwd=ROOT, capture_output=True, text=True,
                                      env=env).stdout.strip()).tz_convert("UTC") for h, _ in ev]
    log = [pd.Timestamp(l.split()[0]) for l in (ROOT / "research" / "holdout_access.log").read_text().splitlines()]
    fig, ax = plt.subplots(figsize=(7.2, 2.8))
    x = np.arange(len(ev))
    ax.plot(x, np.zeros(len(x)), color=C["grey"], lw=1)
    for i, ((h, t), tt) in enumerate(zip(ev, ts)):
        col = C["red"] if h in ("778f495",) else C["blue"] if h in ("550ac31", "064f916", "5c56de1", "1b8c122") else C["grey"]
        ax.plot(i, 0, "o", color=col, ms=6)
        ax.text(i + (0.25 if h == "2b4d8b3" else 0), 0.35 if i % 2 == 0 else -0.35, f"{t}\n{h} {tt.strftime('%H:%M')}", ha="center",
                va="bottom" if i % 2 == 0 else "top", fontsize=7.2)
    ax.annotate(f"holdout data accessed\n({len(log)} log entries, {log[0].strftime('%H:%M')}-{log[-1].strftime('%H:%M')} UTC)",
                xy=(6.5, 0), xytext=(6.5, -1.0), ha="center", va="top", fontsize=7.2, color=C["red"],
                arrowprops={"arrowstyle": "->", "color": C["red"], "lw": 0.8})
    ax.set_ylim(-1.5, 1.1)
    ax.set_xlim(-0.6, len(ev) - 0.4)
    ax.axis("off")
    ax.set_title(f"Confirmatory protocol, {ts[0].strftime('%d %B %Y')} (UTC): pre-registration and code freeze precede all holdout access")
    fig.tight_layout()
    save(fig, "fig_timeline")


ALL = [f_coverage, f_reliability, f_dll, f_clv_dist, f_roi_clv, f_test3, f_bankroll, f_power, f_kelly, f_timeline]

if __name__ == "__main__":
    for f in ALL:
        f()
        print("ok", f.__name__)
