"""Matchday forecasts: expected goals, chances, likely scores and a short "why".

Forecasts only. This explains and forecasts football; it gives no betting advice.
"""

import numpy as np
import pandas as pd

from src.models.match_model import SETTINGS, markets, score_table

RANK_WORDS = {1: "the best", 2: "the 2nd best", 3: "the 3rd best"}


def expected_goals(ratings, base, bonus, home, away, scale):
    h, a = ratings.loc[home], ratings.loc[away]
    return (scale * np.exp(base + bonus + h["attack"] - a["defence"]),
            scale * np.exp(base + a["attack"] - h["defence"]))  # fmt: skip


def likely_scores(table: np.ndarray, n: int = 3) -> list[tuple[str, float]]:
    order = np.argsort(table, axis=None)[::-1][:n]
    return [(f"{h}-{a}", float(table[h, a])) for h, a in zip(*np.unravel_index(order, table.shape))]


def rank_text(rank: int, teams: int, good: str, bad: str) -> str | None:
    """'the 2nd best attack' for the top 3, 'the 3rd weakest attack' for the bottom 3."""
    if rank <= 3:
        return f"{RANK_WORDS[rank]} {good}"
    from_bottom = teams - rank + 1
    if from_bottom <= 3:
        return f"{RANK_WORDS[from_bottom].replace('best', 'weakest')} {bad}"
    return None


def team_facts(team: str, now: pd.DataFrame, change: pd.DataFrame | None) -> list[tuple[float, str]]:
    """(size, sentence) about one team. Ratings are compared with the league average.

    attack +0.2 = creates exp(0.2) - 1 = 22% more xG than an average team.
    defence +0.2 = allows 18% less xG than an average team.
    change: how much each rating moved over the last 4 weeks (league average = 0).
    """
    facts = []
    rel = now - now.mean()
    n = len(now)
    attack_rank = int(now["attack"].rank(ascending=False)[team])
    defence_rank = int(now["defence"].rank(ascending=False)[team])
    attack, defence = rel.loc[team, "attack"], rel.loc[team, "defence"]
    words = rank_text(attack_rank, n, "attack", "attack")
    if words:
        more = "more" if attack > 0 else "less"
        facts.append((abs(attack), f"{team} have {words} in the league: they create about "
                      f"{abs(np.exp(attack) - 1):.0%} {more} xG than an average team."))  # fmt: skip
    words = rank_text(defence_rank, n, "defence", "defence")
    if words:
        less = "less" if defence > 0 else "more"
        facts.append((abs(defence), f"{team} have {words} in the league: they allow about "
                      f"{abs(1 - np.exp(-defence)):.0%} {less} xG than an average team."))  # fmt: skip
    if change is not None and team in change.index:
        for part, verb in [("attack", "create"), ("defence", "allow")]:
            moved = change.loc[team, part]
            if abs(moved) >= 0.10 and not np.isnan(moved):
                direction = "improved" if moved > 0 else "got worse"
                factor = np.exp(moved if part == "attack" else -moved) - 1
                facts.append((abs(moved) * 0.9, f"{team}'s {part} has {direction} over the last "
                              f"4 weeks (they {verb} about {abs(factor):.0%} "
                              f"{'more' if factor > 0 else 'less'} xG than 4 weeks ago)."))  # fmt: skip
    return facts


def why(home, away, now, change=None, max_facts=3) -> list[str]:
    """The biggest facts about the two teams, biggest first."""
    facts = team_facts(home, now, change) + team_facts(away, now, change)
    facts.sort(key=lambda f: -f[0])
    if not facts:
        return ["Two teams close to the league average: home advantage decides most of the difference."]
    return [text for _, text in facts[:max_facts]]


def forecast(fixtures, ratings, base, bonus, change=None, model="dixon_coles") -> pd.DataFrame:
    """One row per fixture. ratings: the teams of this season, before the matchday."""
    s = SETTINGS[model]
    rows = []
    for _, f in fixtures.iterrows():
        home_xg, away_xg = expected_goals(ratings, base, bonus, f["home_team"], f["away_team"], s["scale"])
        table = score_table(home_xg, away_xg, s["rho"])
        m = markets(table)
        rows.append({
            **f.to_dict(), "home_xg": home_xg, "away_xg": away_xg,
            "p_home": m["p_home"], "p_draw": m["p_draw"], "p_away": m["p_away"],
            "p_over_2_5": m["p_over"], "p_under_2_5": 1 - m["p_over"], "p_btts": m["p_btts"],
            "likely_scores": likely_scores(table),
            # chances of every score from 0-0 to 5-5: grid[home goals][away goals]
            "score_grid": np.round(table[:6, :6], 4).tolist(),
            "why": why(f["home_team"], f["away_team"], ratings, change),
        })  # fmt: skip
    return pd.DataFrame(rows)
