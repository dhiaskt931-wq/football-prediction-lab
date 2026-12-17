import numpy as np
import pytest
from scipy.special import iv

from src.models.match_model import fit_settings, markets, predict, score_table


def test_table_is_a_proper_set_of_chances():
    table = score_table(2.8, 1.1, rho=-0.1)
    assert table.sum() == pytest.approx(1) and (table >= 0).all()


def test_poisson_by_hand():
    # Both teams 1 goal on average: total is Poisson(2)
    m = markets(score_table(1.0, 1.0))
    assert m["p_over"] == pytest.approx(1 - 5 * np.exp(-2), abs=1e-6)
    assert m["p_draw"] == pytest.approx(np.exp(-2) * iv(0, 2), abs=1e-6)
    assert m["p_home"] == pytest.approx(m["p_away"])
    assert m["p_btts"] == pytest.approx((1 - np.exp(-1)) ** 2, abs=1e-6)
    assert m["p_home"] + m["p_draw"] + m["p_away"] == pytest.approx(1)


def test_negative_rho_means_more_draws():
    plain, dixon = markets(score_table(1.4, 1.1)), markets(score_table(1.4, 1.1, -0.1))
    assert dixon["p_draw"] > plain["p_draw"]
    assert score_table(1.4, 1.1, -0.1)[0, 0] > score_table(1.4, 1.1)[0, 0]


def test_impossible_rho_is_refused():
    with pytest.raises(ValueError):
        score_table(3.0, 3.0, rho=0.5)


def test_fit_finds_the_scale_used_to_make_the_data():
    rng = np.random.default_rng(0)
    xg_home, xg_away = rng.uniform(0.8, 2.5, 3000), rng.uniform(0.5, 2.0, 3000)
    goals_home, goals_away = rng.poisson(1.2 * xg_home), rng.poisson(1.2 * xg_away)
    fitted = fit_settings(xg_home, xg_away, goals_home, goals_away, dixon_coles=False)
    assert fitted["scale"] == pytest.approx(1.2, abs=0.03)


def test_predict_keeps_the_match_order():
    p = predict(np.array([2.0, 0.5]), np.array([0.5, 2.0]))
    assert p.loc[0, "p_home"] > 0.5 > p.loc[1, "p_home"]
