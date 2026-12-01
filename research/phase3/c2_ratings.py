"""C2a: Elo and pi-ratings -> 1X2 via ordered logit.

Protocol (no evaluation-period information used for tuning):
  * warm-up 2005/06-2007/08; TUNING seasons 2008/09-2011/12: rating hyperparameters chosen by
    coordinate descent on the ordered-logit log loss of those seasons (all 8 leagues);
  * EVALUATION 2012/13-2023/24: for each season S the ordered logit (league-specific cutpoints)
    is refit on seasons 2008/09..S-1 and predicts S -> out-of-sample probabilities.
Outputs: cache/pred_<model>.pkl (match_id, pH, pD, pA), results/c2_ratings_tuning.csv
"""
from __future__ import annotations

import itertools
import json

import numpy as np
import pandas as pd

from common import CACHE, OUT, dev_dataset
from edgelab.evaluation.metrics import log_loss
from edgelab.features.elo import EloParams, compute_elo
from edgelab.features.pi import PiParams, compute_pi
from edgelab.models.ordered_logit import OrderedLogit

TUNE = ["0809", "0910", "1011", "1112"]
EVAL = ["1213", "1314", "1415", "1516", "1617", "1718", "1819", "1920", "2021", "2122", "2223", "2324"]
Y = {"H": 0, "D": 1, "A": 2}
LOG = []


def tune_loss(df, feats, cols):
    d = df[df.season.isin(TUNE)].merge(feats, on="match_id")
    ol = OrderedLogit().fit(d[cols].to_numpy(), d.ftr.to_numpy(), d.league.to_numpy())
    P = ol.predict_proba(d[cols].to_numpy(), d.league.to_numpy())
    return float(log_loss(P, d.ftr.map(Y).to_numpy()).mean())


def coord_descent(df, make_feats, cols, grid, start, name, passes=2):
    best = dict(start)
    best_loss = tune_loss(df, make_feats(best), cols)
    LOG.append({"model": name, **best, "tune_ll": best_loss})
    for _ in range(passes):
        improved = False
        for k, values in grid.items():
            for v in values:
                if v == best[k]:
                    continue
                cand = {**best, k: v}
                loss = tune_loss(df, make_feats(cand), cols)
                LOG.append({"model": name, **cand, "tune_ll": loss})
                if loss < best_loss - 1e-6:
                    best, best_loss, improved = cand, loss, True
        print(name, best, round(best_loss, 5))
        if not improved:
            break
    return best, best_loss


def walk_forward(df, feats, cols, name):
    d = df.merge(feats, on="match_id")
    preds = []
    for s in EVAL:
        tr = d[(d.season >= TUNE[0]) & (d.season < s)]
        te = d[d.season == s]
        ol = OrderedLogit().fit(tr[cols].to_numpy(), tr.ftr.to_numpy(), tr.league.to_numpy())
        P = ol.predict_proba(te[cols].to_numpy(), te.league.to_numpy())
        preds.append(pd.DataFrame({"match_id": te.match_id.values, "pH": P[:, 0], "pD": P[:, 1], "pA": P[:, 2]}))
    out = pd.concat(preds, ignore_index=True)
    out.to_pickle(CACHE / f"pred_{name}.pkl")
    return out


def main():
    df = dev_dataset()
    elo_grid = {"k": [4, 5, 6, 7.5, 10, 12.5, 15, 20, 25, 30, 40], "home_adv": [0, 20, 40, 60, 80, 100],
                "gd_lambda": [0.0, 0.5, 0.75, 1.0, 1.25], "season_regression": [0.0, 0.1, 0.2, 0.33, 0.5]}
    elo_best, elo_ll = coord_descent(df, lambda p: compute_elo(df, EloParams(**p)), ["elo_diff"], elo_grid,
                                     {"k": 20, "home_adv": 60, "gd_lambda": 0.5, "season_regression": 0.2}, "elo")
    pi_grid = {"lam": [0.02, 0.035, 0.05, 0.07, 0.1], "gamma": [0.3, 0.5, 0.7, 0.9],
               "season_regression": [0.0, 0.1, 0.2, 0.33]}
    pi_best, pi_ll = coord_descent(df, lambda p: compute_pi(df, PiParams(**p)), ["pi_gd"], pi_grid,
                                   {"lam": 0.035, "gamma": 0.7, "season_regression": 0.0}, "pi")
    pd.DataFrame(LOG).to_csv(OUT / "c2_ratings_tuning.csv", index=False)
    (OUT / "c2_ratings_best.json").write_text(json.dumps({"elo": elo_best, "elo_tune_ll": elo_ll,
                                                          "pi": pi_best, "pi_tune_ll": pi_ll,
                                                          "n_configs_evaluated": len(LOG)}, indent=2))
    elo = compute_elo(df, EloParams(**elo_best))
    pi = compute_pi(df, PiParams(**pi_best))
    elo.to_pickle(CACHE / "feat_elo_tuned.pkl")
    pi.to_pickle(CACHE / "feat_pi_tuned.pkl")
    walk_forward(df, elo, ["elo_diff"], "elo")
    walk_forward(df, pi, ["pi_gd"], "pi")
    both = elo.merge(pi, on="match_id")
    walk_forward(df, both, ["elo_diff", "pi_gd"], "elo_pi")
    print("tuning configs evaluated:", len(LOG))


if __name__ == "__main__":
    main()
