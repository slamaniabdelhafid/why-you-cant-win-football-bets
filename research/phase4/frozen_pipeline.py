"""Frozen prediction pipeline for the pre-registered holdout tests (no tuning happens here).

Re-creates, for arbitrary target seasons, exactly the Phase 3 out-of-sample models with the hyperparameters
frozen from development data (research/phase3/results/c2_*_best.json, copied into FROZEN below):
  elo_pi : ordered logit on [tuned Elo diff, tuned pi ĝ], league cutpoints, trained on 2008/09..S−1
  dc     : Dixon–Coles, xi=0.0019/day, l2=3, 4-year window, refit twice weekly, per pool
  lgbm   : LightGBM on as-of features, 8 leaves, 152 trees (1X2) / 113 trees (O/U), trained on 2007/08..S−1
  ens    : simple mean of {elo_pi, dc, lgbm} for 1X2 and {dc, lgbm} for O/U 2.5
Every target season S is predicted only from matches before S (ratings/form/DC fits are as-of each match).

`predict(matches, targets)` takes a match frame (results for all seasons up to the last target) and returns
one row per target match with columns <model>_<pH|pD|pA|pO|pU>.
"""
from __future__ import annotations

import lightgbm as lgb
import numpy as np
import pandas as pd

from p4common import SEED  # noqa: F401  (sets sys.path)
from edgelab.evaluation.metrics import outcome_index
from edgelab.features.elo import EloParams, compute_elo
from edgelab.features.form import compute_form, season_team_counts
from edgelab.features.pi import PiParams, compute_pi
from edgelab.models.dixon_coles import DCParams, walk_forward_dc
from edgelab.models.ordered_logit import OrderedLogit

FROZEN = {
    "elo": {"k": 10, "home_adv": 20, "gd_lambda": 0.75, "season_regression": 0.0},
    "pi": {"lam": 0.035, "gamma": 0.9, "season_regression": 0.1},
    "dc": {"xi": 0.0019, "l2": 3.0},
    "ol_first_train": "0809",
    "ml_first_train": "0708",
    "lgbm": {"1X2": {"num_leaves": 8, "n_est": 152}, "OU25": {"num_leaves": 8, "n_est": 113}},
    "seed": 20261130,
}
C1 = ["pH", "pD", "pA"]
CO = ["pO", "pU"]


def make_lgb(nl, n_est, multi):
    return lgb.LGBMClassifier(objective="multiclass" if multi else "binary", num_leaves=nl, learning_rate=0.03,
                              n_estimators=n_est, min_child_samples=100, subsample=0.8, subsample_freq=1,
                              colsample_bytree=0.8, reg_lambda=1.0, random_state=FROZEN["seed"], verbose=-1,
                              deterministic=True, force_row_wise=True)


def features(m: pd.DataFrame, leagues) -> tuple[pd.DataFrame, list[str]]:
    elo = compute_elo(m, EloParams(**FROZEN["elo"]))
    pi = compute_pi(m, PiParams(**FROZEN["pi"]))
    form = compute_form(m, season_team_counts(m))
    X = m[["match_id", "league", "season", "ftr", "fthg", "ftag", "match_date"]].merge(elo, on="match_id") \
        .merge(pi, on="match_id").merge(form, on="match_id")
    for lg in leagues:
        X[f"lg_{lg}"] = (X.league == lg).astype(float)
    drop = {"match_id", "league", "season", "ftr", "fthg", "ftag", "match_date"}
    return X, [c for c in X.columns if c not in drop]


def predict(m: pd.DataFrame, targets: list[str]) -> pd.DataFrame:
    m = m[m.ftr.notna()].sort_values(["match_date", "league", "home_team"]).reset_index(drop=True)
    leagues = sorted(m.league.unique())   # identical to Phase 3: all 8 leagues
    X, cols = features(m, leagues)
    out = pd.DataFrame({"match_id": m.loc[m.season.isin(targets), "match_id"].values})
    # elo_pi ordered logit
    parts = []
    for s in targets:
        tr = X[(X.season >= FROZEN["ol_first_train"]) & (X.season < s)]
        te = X[X.season == s]
        ol = OrderedLogit().fit(tr[["elo_diff", "pi_gd"]].to_numpy(), tr.ftr.to_numpy(), tr.league.to_numpy())
        P = ol.predict_proba(te[["elo_diff", "pi_gd"]].to_numpy(), te.league.to_numpy())
        parts.append(pd.DataFrame(P, columns=[f"elo_pi_{c}" for c in C1]).assign(match_id=te.match_id.values))
    out = out.merge(pd.concat(parts), on="match_id", how="left")
    # Dixon–Coles
    dc, _ = walk_forward_dc(m, targets, DCParams(**FROZEN["dc"]))
    out = out.merge(dc[["match_id"] + C1 + CO].rename(columns={c: f"dc_{c}" for c in C1 + CO}), on="match_id",
                    how="left")
    # LightGBM
    Xm = X[X.season >= FROZEN["ml_first_train"]]
    parts = []
    for s in targets:
        tr, te = Xm[Xm.season < s], Xm[Xm.season == s]
        o = pd.DataFrame({"match_id": te.match_id.values})
        for market, names in (("1X2", C1), ("OU25", CO)):
            p = FROZEN["lgbm"][market]
            gb = make_lgb(p["num_leaves"], p["n_est"], market == "1X2").fit(tr[cols], outcome_index(tr, market))
            o[[f"lgbm_{c}" for c in names]] = gb.predict_proba(te[cols])
        parts.append(o)
    out = out.merge(pd.concat(parts), on="match_id", how="left")
    for c in C1:
        out[f"ens_{c}"] = out[[f"elo_pi_{c}", f"dc_{c}", f"lgbm_{c}"]].mean(axis=1, skipna=False)
    for c in CO:
        out[f"ens_{c}"] = out[[f"dc_{c}", f"lgbm_{c}"]].mean(axis=1, skipna=False)
    return out
