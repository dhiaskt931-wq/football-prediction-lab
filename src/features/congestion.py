"""Fixture congestion: cup and European matches around a Bundesliga game.

Source: openfootball (public domain, CC0), in data/raw/openfootball/.
Complete only for 2020/21-2024/25: the Europa League is missing before
2020/21, the Europa and Conference League in 2025/26 (see PROGRESS.md).
"""

import pandas as pd

from src.config import RAW_DIR
from src.data.openfootball import dated_lines, teams_and_score

FOLDER = RAW_DIR / "openfootball"
COMPLETE_SEASONS = [2020, 2021, 2022, 2023, 2024]
EUROPE = ["cl", "el", "conf"]


def parse(text: str, start_year: int, competition: str) -> list[dict]:
    """Every (date, team) of a German club in one openfootball file."""
    rows = []
    for day, line in dated_lines(text, start_year):
        if day is None or line.startswith(("=", "#", "▪")):
            continue
        teams, score = teams_and_score(line)
        if score is None:
            continue  # only matches that were played
        rows += [{"date": day, "team": team, "competition": competition} for team in teams]
    return rows


def load_other_matches() -> pd.DataFrame:
    """All European and DFB-Pokal matches of German clubs we have."""
    rows = []
    for path in sorted((FOLDER / "europe").glob("*.txt")):
        season, competition = path.stem.split("_")
        rows += parse(path.read_text("utf8"), int(season[:4]), competition)
    for path in sorted((FOLDER / "pokal").glob("*.txt")):
        rows += parse(path.read_text("utf8"), int(path.stem[:4]), "pokal")
    return pd.DataFrame(rows).drop_duplicates().sort_values("date", ignore_index=True)


def add_congestion(matches: pd.DataFrame, other: pd.DataFrame) -> pd.DataFrame:
    """Per side: rest days, and a match in the 4 days before/after.

    "cup" = European or DFB-Pokal match, "europe" and "pokal" = only those.

    Fixture dates are published weeks ahead, so they are known before kick-off.
    """
    league = pd.concat([
        matches[["match_date", "home_team"]].set_axis(["date", "team"], axis=1),
        matches[["match_date", "away_team"]].set_axis(["date", "team"], axis=1),
    ]).assign(competition="league")  # fmt: skip
    every = pd.concat([league, other]).sort_values("date")
    by_team = {t: g for t, g in every.groupby("team")}
    window = pd.Timedelta(days=4)
    groups = {"cup": EUROPE + ["pokal"], "europe": EUROPE, "pokal": ["pokal"]}
    out = {}
    for side in ["home", "away"]:
        columns = {f"{side}_rest_days": []}
        for name in groups:
            columns[f"{side}_{name}_before"], columns[f"{side}_{name}_after"] = [], []
        for day, team in zip(matches["match_date"], matches[f"{side}_team"]):
            games = by_team[team]
            earlier = games.loc[games["date"] < day, "date"]
            columns[f"{side}_rest_days"].append(min((day - earlier.max()).days, 14) if len(earlier) else 14)
            for name, competitions in groups.items():
                dates = games.loc[games["competition"].isin(competitions), "date"]
                columns[f"{side}_{name}_before"].append(((dates < day) & (dates >= day - window)).any())
                columns[f"{side}_{name}_after"].append(((dates > day) & (dates <= day + window)).any())
        out |= columns
    return matches.assign(**out)
