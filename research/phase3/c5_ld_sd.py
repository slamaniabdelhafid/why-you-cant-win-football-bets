"""Helper for C5: per-match SD of (model - market) log loss and the matchweek design effect."""
from __future__ import annotations

import numpy as np
import pandas as pd

from c3_compare import COLS, load_preds, market_frame
from common import OUT, TOP5, dev_dataset
from edgelab.evaluation.compare import cluster_dm, matchweek
from edgelab.evaluation.metrics import log_loss, outcome_index


def main():
    df = dev_dataset()
    df = df[df.league.isin(TOP5)]
    rows = []
    for market in ("1X2", "OU25"):
        d = market_frame(df, market)
        y_all = None
        for n, p in load_preds(market).items():
            dd = d.merge(p.rename(columns={c: f"q_{c}" for c in COLS[market]}), on="match_id")
            y = outcome_index(dd, market)
            dlt = log_loss(dd[[f"q_{c}" for c in COLS[market]]].to_numpy(), y) - \
                log_loss(dd[[f"m_{c}" for c in COLS[market]]].to_numpy(), y)
            r = cluster_dm(dlt, matchweek(dd.match_date))
            iid_se = dlt.std(ddof=1) / np.sqrt(len(dlt))
            rows.append({"market": market, "model": n, "n": len(dlt), "sd": dlt.std(ddof=1),
                         "deff": (r["se"] / iid_se) ** 2})
    pd.DataFrame(rows).to_csv(OUT / "c5_ld_sd.csv", index=False)
    print(pd.DataFrame(rows))


if __name__ == "__main__":
    main()
