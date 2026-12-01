"""C2b: Dixon-Coles walk-forward. Tune xi (time decay) and l2 (ridge) on 2008/09-2011/12 by the sum
of 1X2 and O/U 2.5 log loss of out-of-sample (refit twice weekly) predictions; then predict 2012/13-2023/24.
Outputs: cache/pred_dc.pkl, results/c2_dc_tuning.csv, results/c2_dc_fit_diagnostics.csv
"""
from __future__ import annotations

import json

import numpy as np
import pandas as pd

from common import CACHE, OUT, dev_dataset
from edgelab.evaluation.metrics import log_loss, outcome_index
from edgelab.models.dixon_coles import DCParams, walk_forward_dc

TUNE = ["0809", "0910", "1011", "1112"]
EVAL = ["1213", "1314", "1415", "1516", "1617", "1718", "1819", "1920", "2021", "2122", "2223", "2324"]


def score(df, preds):
    d = df.merge(preds, on="match_id")
    ll1 = log_loss(d[["pH", "pD", "pA"]].to_numpy(), outcome_index(d, "1X2")).mean()
    llo = log_loss(d[["pO", "pU"]].to_numpy(), outcome_index(d, "OU25")).mean()
    return float(ll1), float(llo)


def main():
    df = dev_dataset()
    rows = []
    best = None
    for xi in (0.0, 0.001, 0.0019, 0.003, 0.005):
        p = DCParams(xi=xi, l2=1.0)
        pr, dg = walk_forward_dc(df, TUNE, p)
        ll1, llo = score(df, pr)
        rows.append({"xi": xi, "l2": 1.0, "ll_1x2": ll1, "ll_ou": llo, "sum": ll1 + llo,
                     "conv_rate": dg.converged.mean()})
        print(rows[-1])
    best_xi = min(rows, key=lambda r: r["sum"])["xi"]
    for l2 in (0.3, 3.0, 10.0):
        p = DCParams(xi=best_xi, l2=l2)
        pr, dg = walk_forward_dc(df, TUNE, p)
        ll1, llo = score(df, pr)
        rows.append({"xi": best_xi, "l2": l2, "ll_1x2": ll1, "ll_ou": llo, "sum": ll1 + llo,
                     "conv_rate": dg.converged.mean()})
        print(rows[-1])
    tun = pd.DataFrame(rows)
    tun.to_csv(OUT / "c2_dc_tuning.csv", index=False)
    b = tun.loc[tun["sum"].idxmin()]
    best = DCParams(xi=float(b.xi), l2=float(b.l2))
    print("best", best)
    pr, dg = walk_forward_dc(df, EVAL, best)
    pr.to_pickle(CACHE / "pred_dc.pkl")
    dg.to_csv(OUT / "c2_dc_fit_diagnostics.csv", index=False)
    (OUT / "c2_dc_best.json").write_text(json.dumps({"xi": best.xi, "l2": best.l2, "n_configs": len(rows),
                                                     "eval_fits": len(dg), "converged_frac": float(dg.converged.mean()),
                                                     "rho_mean": float(dg.rho.mean()), "rho_min": float(dg.rho.min()),
                                                     "rho_max": float(dg.rho.max()),
                                                     "home_mean": float(dg.home.mean())}, indent=2))
    print(dg.groupby("pool")[["rho", "home", "mu", "nit"]].mean(), dg.converged.mean())


if __name__ == "__main__":
    main()
