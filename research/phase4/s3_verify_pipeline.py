"""Verify the frozen holdout pipeline on development data: re-predict 2022/23 + 2023/24 ("pseudo-holdout")
from scratch and compare with the Phase 3 cached out-of-sample predictions (must agree; DC may differ
slightly because its warm starts begin at a different date)."""
from __future__ import annotations

import pandas as pd

from p4common import CACHE, OUT, dev_dataset
from frozen_pipeline import predict

TARGETS = ["2223", "2324"]


def main():
    df = dev_dataset()
    new = predict(df, TARGETS)
    rows = []
    for model, cols in (("elo_pi", ["pH", "pD", "pA"]), ("dc", ["pH", "pD", "pA", "pO", "pU"]),
                        ("lgbm", ["pH", "pD", "pA", "pO", "pU"])):
        old = pd.read_pickle(CACHE / f"pred_{model}.pkl")
        j = new.merge(old, on="match_id", how="inner")
        for c in cols:
            diff = (j[f"{model}_{c}"] - j[c]).abs()
            rows.append({"model": model, "col": c, "n": len(j), "max_abs_diff": diff.max(), "mean_abs_diff": diff.mean()})
    r = pd.DataFrame(rows)
    r.to_csv(OUT / "s3_verify_pipeline.csv", index=False)
    new.to_pickle(CACHE / "p4_pseudo_holdout_preds.pkl")
    print(r.to_string(index=False))


if __name__ == "__main__":
    main()
