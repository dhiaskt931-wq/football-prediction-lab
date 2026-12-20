"""Attack and defence ratings from xG, recent matches weighted more.

The model behind it, for one team in one match:
    expected xG = exp(base + home * home_bonus + attack[team] - defence[opponent])
Higher attack = creates more. Higher defence = allows less. 0 = average.
Each past match counts 0.5 ** (age in days / half_life).
"""

import numpy as np
import pandas as pd
from scipy.optimize import minimize

from src.data.xg_calibration import pick
from src.features.league import newcomer_level, newcomers, teams_per_season


def fit(rows: pd.DataFrame, day, half_life: float, prior: dict, strength: float):
    """Fit the ratings with all team-match rows played before `day`.

    prior: where each team's attack/defence is pulled to when it has little
    data (0, 0 for most teams, the newcomer level for promoted teams).
    strength: how hard that pull is (like a few extra matches at the prior).
    """
    rows = rows[rows["match_date"] < day]
    weight = 0.5 ** ((day - rows["match_date"]).dt.days.to_numpy() / half_life)
    keep = weight > 1e-3
    rows, weight = rows[keep], weight[keep]
    teams = sorted(set(rows["team"]) | set(rows["opponent"]) | set(prior))
    index = {t: i for i, t in enumerate(teams)}
    n = len(teams)
    team = rows["team"].map(index).to_numpy()
    opponent = rows["opponent"].map(index).to_numpy()
    home = rows["is_home"].to_numpy(float)
    xg = rows["xg"].to_numpy()
    prior_attack = np.array([prior.get(t, (0.0, 0.0))[0] for t in teams])
    prior_defence = np.array([prior.get(t, (0.0, 0.0))[1] for t in teams])

    def loss_and_gradient(p):
        base, bonus, attack, defence = p[0], p[1], p[2 : 2 + n], p[2 + n :]
        rate = np.exp(base + bonus * home + attack[team] - defence[opponent])
        # Poisson loss: works for non-whole numbers like xG too
        loss = np.sum(weight * (rate - xg * np.log(rate)))
        loss += strength * (np.sum((attack - prior_attack) ** 2) + np.sum((defence - prior_defence) ** 2))  # fmt: skip
        r = weight * (rate - xg)
        gradient = np.concatenate([
            [r.sum(), (r * home).sum()],
            np.bincount(team, r, n) + 2 * strength * (attack - prior_attack),
            -np.bincount(opponent, r, n) + 2 * strength * (defence - prior_defence),
        ])  # fmt: skip
        return loss, gradient

    start = np.concatenate([[np.log(xg.mean()), 0.1], prior_attack, prior_defence])
    p = minimize(loss_and_gradient, start, jac=True, method="L-BFGS-B").x
    ratings = pd.DataFrame({"attack": p[2 : 2 + n], "defence": p[2 + n :]}, index=teams)
    return ratings, p[0], p[1]


# half_life and strength: chosen on 2018/19-2020/21 in milestone 9
def xg_rows(team_xg: pd.DataFrame, source) -> pd.DataFrame:
    """The xG rows the ratings use: one source, or a list in priority order."""
    return pick(team_xg, [source] if isinstance(source, str) else list(source))


def season_prior(matches: pd.DataFrame, end_rows: list, season: int) -> dict:
    """Promoted teams start at the newcomer level, everybody else at 0."""
    new = newcomers(matches, season)
    if not new:
        return {}
    end = pd.DataFrame(end_rows).set_index(["season", "team"])
    level = newcomer_level(end, matches, season)
    return {t: (level["attack"], level["defence"]) for t in new}


def xg_ratings(matches, team_xg, half_life=120.0, strength=1.0, source="understat_archive"):
    """Pre-match ratings and predicted xG for every match with known xG.

    source: one source name, or a list (first source that has a match wins).
    Returns (per match, ratings after each season).
    """
    rows = xg_rows(team_xg, source)
    home = rows[rows["is_home"]]
    known = pd.MultiIndex.from_frame(home[["season", "team", "opponent"]])
    has = pd.MultiIndex.from_frame(matches[["season", "home_team", "away_team"]]).isin(known)
    has_xg = matches[has]
    out, end_rows = [], []
    for season in sorted(has_xg["season"].unique()):
        this = has_xg[has_xg["season"] == season]
        prior = season_prior(matches, end_rows, season)
        for day, games in this.groupby("match_date", sort=True):
            if (rows["match_date"] < day).sum() == 0:
                continue  # the very first day: nothing known yet
            ratings, base, bonus = fit(rows, day, half_life, prior, strength)
            r = lambda t: ratings.loc[t] if t in ratings.index else pd.Series({"attack": 0.0, "defence": 0.0})  # noqa: E731,E501
            for i, g in games.iterrows():
                h, a = r(g["home_team"]), r(g["away_team"])
                out.append({
                    "index": i, "home_attack": h["attack"], "home_defence": h["defence"],
                    "away_attack": a["attack"], "away_defence": a["defence"],
                    "pred_home_xg": np.exp(base + bonus + h["attack"] - a["defence"]),
                    "pred_away_xg": np.exp(base + a["attack"] - h["defence"]),
                    "base": base, "home_bonus": bonus,
                })  # fmt: skip
        last = this["match_date"].max() + pd.Timedelta(days=1)
        ratings, _, _ = fit(rows, last, half_life, prior, strength)
        end_rows += [{"season": season, "team": t, **ratings.loc[t]} for t in teams_per_season(matches)[season]]  # fmt: skip
    per_match = pd.DataFrame(out).set_index("index").reindex(matches.index)
    return per_match, pd.DataFrame(end_rows)


def ratings_on(matches, team_xg, day, end_of_seasons, half_life=120.0, strength=1.0,
               source="understat_archive"):
    """Ratings for matches on `day`, from xG rows played before it.

    end_of_seasons: the second result of xg_ratings() (for the newcomer level).
    Returns (ratings per team, base, home_bonus).
    """
    day = pd.Timestamp(day)
    season = day.year if day.month >= 7 else day.year - 1
    end_rows = end_of_seasons[end_of_seasons["season"] < season].to_dict("records")
    prior = season_prior(matches, end_rows, season)
    return fit(xg_rows(team_xg, source), day, half_life, prior, strength)
