"""C2c: ML models on engineered as-of-kickoff features (no odds as inputs).

Features: tuned Elo diff, pi-ratings, rolling form (goals, points, shots, shots on target; 5/10 games),
venue form, rest days, season progress, league scoring rate, league one-hot.
Models: multinomial logistic regression (standardised, median-imputed + missing flags) and LightGBM.
Protocol: hyperparameters chosen on train 2007/08-2010/11 / validate 2011/12 (pre-evaluation);
then for each evaluation season S: train on 2007/08..S-1, predict S. Same for O/U 2.5 (binary).
Outputs: cache/pred_lr.pkl, pred_lgbm.pkl (1X2 + O/U columns), results/c2_ml_tuning.csv
"""
from __future__ import annotations

import json

import lightgbm as lgb
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.impute import SimpleImputer

from common import CACHE, OUT, SEED, dev_dataset
from edgelab.evaluation.metrics import log_loss, outcome_index
from edgelab.features.form import compute_form, season_team_counts

EVAL = ["1213", "1314", "1415", "1516", "1617", "1718", "1819", "1920", "2021", "2122", "2223", "2324"]
FIRST_TRAIN = "0708"


def build_X(df):
    f = cache_or(lambda: compute_form(df, season_team_counts(df)), "feat_form.pkl")
    elo = pd.read_pickle(CACHE / "feat_elo_tuned.pkl")
    pi = pd.read_pickle(CACHE / "feat_pi_tuned.pkl")
    X = df[["match_id", "league", "season", "ftr", "fthg", "ftag", "match_date"]].merge(elo, on="match_id") \
        .merge(pi, on="match_id").merge(f, on="match_id")
    for lg in sorted(df.league.unique()):
        X[f"lg_{lg}"] = (X.league == lg).astype(float)
    drop = {"match_id", "league", "season", "ftr", "fthg", "ftag", "match_date"}
    cols = [c for c in X.columns if c not in drop]
    return X, cols


def cache_or(fn, name):
    p = CACHE / name
    if p.exists():
        return pd.read_pickle(p)
    v = fn()
    v.to_pickle(p)
    return v


def make_lr(C):
    return make_pipeline(SimpleImputer(strategy="median", add_indicator=True), StandardScaler(),
                         LogisticRegression(C=C, max_iter=2000))


def make_lgb(nl, n_est, multi=True):
    return lgb.LGBMClassifier(objective="multiclass" if multi else "binary", num_leaves=nl, learning_rate=0.03,
                              n_estimators=n_est, min_child_samples=100, subsample=0.8, subsample_freq=1,
                              colsample_bytree=0.8, reg_lambda=1.0, random_state=SEED, verbose=-1,
                              deterministic=True, force_row_wise=True)


def targets(d, market):
    return outcome_index(d, market)   # 1X2: 0=H,1=D,2=A ; OU: 0=Over,1=Under


def main():
    df = dev_dataset()
    X, cols = build_X(df)
    X = X[X.season >= FIRST_TRAIN]
    tr, va = X[X.season < "1112"], X[X.season == "1112"]
    tuning, best = [], {}
    for market in ("1X2", "OU25"):
        ytr, yva = targets(tr, market), targets(va, market)
        multi = market == "1X2"
        for C in (0.0001, 0.0003, 0.001, 0.003, 0.01, 0.03, 0.1, 1.0):
            m = make_lr(C).fit(tr[cols], ytr)
            ll = log_loss(m.predict_proba(va[cols]), yva).mean()
            tuning.append({"market": market, "model": "lr", "C": C, "val_ll": ll})
        for nl in (4, 8, 16):
            m = make_lgb(nl, 2000, multi).fit(tr[cols], ytr, eval_set=[(va[cols], yva)],
                                               callbacks=[lgb.early_stopping(100, verbose=False)])
            ll = log_loss(m.predict_proba(va[cols]), yva).mean()
            tuning.append({"market": market, "model": "lgbm", "num_leaves": nl, "n_est": m.best_iteration_,
                           "val_ll": ll})
        t = pd.DataFrame(tuning)
        t = t[t.market == market]
        lr_b = t[t.model == "lr"].sort_values("val_ll").iloc[0]
        lg_b = t[t.model == "lgbm"].sort_values("val_ll").iloc[0]
        best[market] = {"lr_C": float(lr_b.C), "lgbm_num_leaves": int(lg_b.num_leaves),
                        "lgbm_n_est": int(lg_b.n_est)}
        print(market, best[market])
    pd.DataFrame(tuning).to_csv(OUT / "c2_ml_tuning.csv", index=False)
    (OUT / "c2_ml_best.json").write_text(json.dumps(best, indent=2))

    preds = {"lr": [], "lgbm": []}
    importances = []
    for s in EVAL:
        trs, te = X[X.season < s], X[X.season == s]
        out = {k: pd.DataFrame({"match_id": te.match_id.values}) for k in preds}
        for market, names in (("1X2", ["pH", "pD", "pA"]), ("OU25", ["pO", "pU"])):
            y = targets(trs, market)
            b = best[market]
            lr = make_lr(b["lr_C"]).fit(trs[cols], y)
            gb = make_lgb(b["lgbm_num_leaves"], b["lgbm_n_est"], market == "1X2").fit(trs[cols], y)
            out["lr"][names] = lr.predict_proba(te[cols])
            out["lgbm"][names] = gb.predict_proba(te[cols])
            if s == EVAL[-1]:
                importances.append(pd.Series(gb.booster_.feature_importance("gain"), index=cols, name=market))
        for k in preds:
            preds[k].append(out[k])
        print("season", s, "done")
    for k, v in preds.items():
        pd.concat(v, ignore_index=True).to_pickle(CACHE / f"pred_{k}.pkl")
    imp = pd.concat(importances, axis=1)
    (imp / imp.sum()).sort_values("1X2", ascending=False).round(4).to_csv(OUT / "c2_lgbm_importance.csv")


if __name__ == "__main__":
    main()
