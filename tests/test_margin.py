import numpy as np
import pytest

from edgelab.odds.margin import METHODS, booksum, remove_margin, shin

ODDS = np.array([[1.20, 6.50, 14.0], [2.10, 3.40, 3.60], [1.90, 1.95, np.nan], [3.1, 3.3, 2.4]])


@pytest.mark.parametrize("method", METHODS)
def test_sums_to_one_and_nan_rows(method):
    p = remove_margin(ODDS, method)
    ok = ~np.isnan(p).any(axis=1)
    assert np.allclose(p[ok].sum(axis=1), 1.0, atol=1e-12)
    assert np.isnan(p[2]).all()          # incomplete row
    assert (p[ok] > 0).all()


@pytest.mark.parametrize("method", METHODS)
def test_fair_odds_unchanged(method):
    fair = np.array([[2.0, 4.0, 4.0], [1.25, 8.0, 40 / 3]])  # booksums exactly 1
    assert np.allclose(remove_margin(fair, method), 1 / fair, atol=1e-9)


def test_flb_methods_shift_margin_to_longshots():
    p_prop = remove_margin(ODDS[:1], "proportional")[0]
    for m in ("shin", "power", "odds_ratio"):
        p = remove_margin(ODDS[:1], m)[0]
        assert p[0] > p_prop[0] and p[2] < p_prop[2], m   # favourite up, longshot down


def test_shin_z_reasonable():
    _, z = shin(np.array([[1.95, 3.6, 4.2]]), return_z=True)
    assert 0 < z[0] < 0.1


def test_two_way_shin_close_to_proportional():
    o = np.array([[1.90, 1.95]])
    assert np.allclose(remove_margin(o, "shin"), remove_margin(o, "proportional"), atol=2e-3)


def test_booksum():
    assert np.isclose(booksum(np.array([[2.0, 2.0]]))[0], 1.0)
