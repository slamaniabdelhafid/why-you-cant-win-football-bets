"""E8: information test against the PRE-CLOSING market (the price a live bettor would actually face).
Same protocol as C3: season walk-forward log-pooling blend of (Pinnacle pre-closing, power) + model, vs the
pre-closing market and vs a recalibrated pre-closing market; plus the full-period blend weight b.
For reference, the closing market's own advantage over pre-closing is reported (information arriving later).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from c3_compare import COLS, blend_walk_forward, load_preds
from common import OUT, TOP5, dev_dataset
from edgelab.data.market import market_probs
from edgelab.evaluation.compare import matchweek, paired_compare
from edgelab.evaluation.metrics import log_loss, outcome_index
from edgelab.models.blend import LogPoolBlend


def main():
    df = dev_dataset()
    rows = []
    for market, first in (("1X2", "1213"), ("OU25", "1920")):
        for leagues, tag in ((TOP5, "top5"), (["E1", "N1", "P1"], "expansion")):
            d = df[(df.season >= first) & df.league.isin(leagues)].copy()
            pre = market_probs(d, "pinnacle", "pre_closing", market, "power")
            clo = market_probs(d, "pinnacle", "closing", market, "power")
            ok = ~np.isnan(pre).any(axis=1) & ~np.isnan(clo).any(axis=1)
            d, pre, clo = d[ok].reset_index(drop=True), pre[ok], clo[ok]
            y = outcome_index(d, market)
            cl = matchweek(d.match_date)
            t = paired_compare(log_loss(clo, y), log_loss(pre, y), cl, 1000)
            rows.append({"market": market, "leagues": tag, "model": "CLOSING_vs_pre", "n": len(d),
                         "dLL": t["mean_diff"], "lo": t["ci_low"], "hi": t["ci_high"], "p": t["p_value"]})
            for n, p in load_preds(market).items():
                dd = d.merge(p, on="match_id", how="inner")
                idx = d.match_id.isin(dd.match_id).to_numpy()
                M, Q, yy = pre[idx], dd[COLS[market]].to_numpy(), y[idx]
                Pb, Pr = blend_walk_forward(dd, M, Q, yy, sorted(dd.season.unique()))
                k = ~np.isnan(Pb).any(axis=1)
                c = cl[idx][k]
                tb = paired_compare(log_loss(Pb[k], yy[k]), log_loss(M[k], yy[k]), c, 1000)
                tr = paired_compare(log_loss(Pb[k], yy[k]), log_loss(Pr[k], yy[k]), c, 1000)
                full = LogPoolBlend(True).fit(M, Q, yy, cl[idx])
                rows.append({"market": market, "leagues": tag, "model": n, "n": int(k.sum()),
                             "dLL": tb["mean_diff"], "lo": tb["ci_low"], "hi": tb["ci_high"], "p": tb["p_value"],
                             "dLL_vs_recal": tr["mean_diff"], "p_vs_recal": tr["p_value"],
                             "b": full.b, "b_z": full.b / full.b_se})
    r = pd.DataFrame(rows)
    r.to_csv(OUT / "c6_e8_preclose_info.csv", index=False)
    txt = r.round(5).to_string(index=False)
    (OUT / "c6_e8_preclose_info.md").write_text(
        "# E8: does any model add information beyond the PRE-CLOSING market?\n\n"
        "dLL = OOS blend(pre + model) − pre-closing market (negative = model adds information). "
        "CLOSING_vs_pre row = closing market − pre-closing market (information that arrives later).\n\n```\n"
        + txt + "\n```\n", encoding="utf-8")
    print(txt)


if __name__ == "__main__":
    main()
