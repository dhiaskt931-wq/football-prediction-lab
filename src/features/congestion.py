"""Fixture congestion: cup and European matches around a Bundesliga game.

Source: openfootball (public domain, CC0), in data/raw/openfootball/.
Complete only for 2020/21-2024/25: the Europa League is missing before
2020/21, the Europa and Conference League in 2025/26 (see PROGRESS.md).
"""

import re
from datetime import date

import pandas as pd

from src.config import RAW_DIR

FOLDER = RAW_DIR / "openfootball"
COMPLETE_SEASONS = [2020, 2021, 2022, 2023, 2024]
EUROPE = ["cl", "el", "conf"]

# openfootball name -> our name. Longest names first, so "1. FC Union Berlin"
# is found before "Union Berlin".
ALIASES = {
    "FC Bayern München": "Bayern Munich", "Bayern München": "Bayern Munich",
    "Borussia Dortmund": "Dortmund", "RB Leipzig": "RB Leipzig",
    "Bayer 04 Leverkusen": "Leverkusen", "Bayer Leverkusen": "Leverkusen",
    "Eintracht Frankfurt": "Ein Frankfurt", "TSG 1899 Hoffenheim": "Hoffenheim",
    "1899 Hoffenheim": "Hoffenheim", "SC Freiburg": "Freiburg",
    "1. FC Union Berlin": "Union Berlin", "Union Berlin": "Union Berlin",
    "VfL Wolfsburg": "Wolfsburg", "VfB Stuttgart": "Stuttgart", "1. FC Köln": "FC Koln",
    "Borussia Mönchengladbach": "M'gladbach", "Bor. Mönchengladbach": "M'gladbach",
    "FC Schalke 04": "Schalke 04", "1. FC Heidenheim 1846": "Heidenheim",
    "1. FSV Mainz 05": "Mainz", "SV Werder Bremen": "Werder Bremen",
    "Werder Bremen": "Werder Bremen", "FC Augsburg": "Augsburg", "Hertha BSC": "Hertha",
    "Hamburger SV": "Hamburg", "Hannover 96": "Hannover", "VfL Bochum": "Bochum",
    "SV Darmstadt 98": "Darmstadt", "Arminia Bielefeld": "Bielefeld",
    "DSC Arminia Bielefeld": "Bielefeld", "Fortuna Düsseldorf": "Fortuna Dusseldorf",
    "SpVgg Greuther Fürth": "Greuther Furth", "1. FC Nürnberg": "Nurnberg",
    "SC Paderborn 07": "Paderborn", "Holstein Kiel": "Holstein Kiel",
    "FC St. Pauli": "St Pauli", "SV 07 Elversberg": "Elversberg",
}  # fmt: skip
MONTHS = {m: i for i, m in enumerate(
    ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"], 1)}  # fmt: skip
DAY_LINE = re.compile(r"^\s*(Mon|Tue|Wed|Thu|Fri|Sat|Sun) ([A-Z][a-z]{2}) (\d{1,2})\b")
TEAM = re.compile("|".join(re.escape(n) for n in sorted(ALIASES, key=len, reverse=True)))


def parse(text: str, start_year: int, competition: str) -> list[dict]:
    """Every (date, team) of a German club in one openfootball file."""
    rows, day = [], None
    for line in text.splitlines():
        found = DAY_LINE.match(line)
        if found:
            month, number = MONTHS[found.group(2)], int(found.group(3))
            year = start_year if month >= 7 else start_year + 1
            day = date(year, month, number)
            line = line[found.end():]
        if day is None or line.startswith(("=", "#", "▪")) or not re.search(r"\d-\d", line):
            continue  # only lines with a result are matches that were played
        for name in TEAM.findall(line):
            rows.append({"date": pd.Timestamp(day), "team": ALIASES[name],
                         "competition": competition})  # fmt: skip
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
