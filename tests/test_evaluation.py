import numpy as np
import pandas as pd

from edgelab.evaluation.compare import cluster_bootstrap_ci, cluster_dm, paired_compare
from edgelab.evaluation.metrics import brier, calibration_slope, log_loss, rps


def test_scores_known_values():
    P = np.array([[0.5, 0.3, 0.2]])
    y = np.array([0])
    assert np.isclose(log_loss(P, y)[0], -np.log(0.5))
    assert np.isclose(brier(P, y)[0], 0.25 + 0.09 + 0.04)
    # RPS: cum p = [0.5, 0.8], cum o = [1, 1] -> ((0.5)^2 + (0.2)^2)/2
    assert np.isclose(rps(P, y)[0], (0.25 + 0.04) / 2)


def test_rps_orders_by_distance():
    y = np.array([0])
    near = np.array([[0.4, 0.5, 0.1]])   # mass on the adjacent outcome
    far = np.array([[0.4, 0.1, 0.5]])    # mass on the far outcome
    assert rps(near, y)[0] < rps(far, y)[0]
    assert np.isclose(brier(near, y)[0], brier(far, y)[0])


def test_calibration_slope_perfect():
    rng = np.random.default_rng(0)
    p = rng.uniform(0.05, 0.95, 20000)
    y = (rng.uniform(size=p.size) > p).astype(int)  # outcome 0 happens with prob p
    a, b = calibration_slope(np.c_[p, 1 - p], y)
    assert abs(a) < 0.1 and abs(b - 1) < 0.1


def test_paired_test_null_and_alternative():
    rng = np.random.default_rng(1)
    clusters = np.repeat(np.arange(400), 10)
    shock = np.repeat(rng.normal(0, 0.05, 400), 10)   # within-cluster correlation
    d0 = shock + rng.normal(0, 0.1, clusters.size)
    r0 = cluster_dm(d0, clusters)
    assert r0["p_value"] > 0.01
    d1 = d0 - 0.02
    r1 = paired_compare(d1, np.zeros_like(d1), clusters, n_boot=500)
    assert r1["p_value"] < 0.01 and r1["ci_high"] < 0


def test_cluster_se_larger_than_iid_with_correlation():
    rng = np.random.default_rng(2)
    clusters = np.repeat(np.arange(200), 20)
    d = np.repeat(rng.normal(0, 1, 200), 20) + rng.normal(0, 0.1, 4000)
    iid_se = d.std(ddof=1) / np.sqrt(d.size)
    assert cluster_dm(d, clusters)["se"] > 3 * iid_se
    lo, hi = cluster_bootstrap_ci(d, clusters, 500)
    assert hi - lo > 2 * 1.96 * iid_se
