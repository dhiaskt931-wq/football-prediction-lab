"""Archived Understat match xG (Wayback Machine + Kaggle), Bundesliga only.

The files are in data/raw/understat_archive/ (see PROGRESS.md for sources).
Private use only: don't commit or republish this data.
"""

import json
import re

import pandas as pd

from src.config import RAW_DIR
from src.data.team_names import UNDERSTAT, our_name
from src.data.xg_sources import check, two_rows_per_match

ARCHIVE_DIR = RAW_DIR / "understat_archive"
WAYBACK_SEASONS = (2017, 2018, 2019)  # Kaggle starts in 2020


def _from_wayback_page(season: int) -> list[dict]:
    text = (ARCHIVE_DIR / "wayback" / f"bundesliga_{season}.html").read_text("utf8")
    found = re.search(r"datesData\s*=\s*JSON\.parse\('(.*?)'\)", text, re.S)
    return json.loads(found.group(1).encode().decode("unicode_escape"))


def _from_wayback_api(season: int) -> list[dict]:
    path = ARCHIVE_DIR / "wayback_api" / f"bundesliga_{season}.json"
    return json.loads(path.read_text("utf8"))["dates"]


def _rows(understat_matches: list[dict], season: int) -> list[dict]:
    return [
        {
            "source_match_id": m["id"],
            "season": season,
            "match_date": m["datetime"],
            "home_team": m["h"]["title"],
            "away_team": m["a"]["title"],
            "home_goals": m["goals"]["h"],
            "away_goals": m["goals"]["a"],
            "home_xg": m["xG"]["h"],
            "away_xg": m["xG"]["a"],
        }
        for m in understat_matches
        if m["isResult"]
    ]


def _from_kaggle() -> pd.DataFrame:
    raw = pd.read_csv(ARCHIVE_DIR / "kaggle" / "bundesliga_raw.csv")
    # "season" there is the year the season ends in, "season_id" the start year
    raw = raw.rename(columns={"game_id": "source_match_id", "date": "match_date"})
    raw["season"] = raw["season_id"]
    keep = ["source_match_id", "season", "match_date", "home_team", "away_team",
            "home_goals", "away_goals", "home_xg", "away_xg"]  # fmt: skip
    return raw[keep]


def load_team_xg(include_partial_2026: bool = False) -> pd.DataFrame:
    """Archived Understat xG in the common format.

    include_partial_2026: the 35 matches of 2026/27 that were archived.
    Only for the comparison with other sources, not for the ratings.
    """
    rows = [r for s in WAYBACK_SEASONS for r in _rows(_from_wayback_page(s), s)]
    if include_partial_2026:
        rows += _rows(_from_wayback_api(2026), 2026)
    matches = pd.concat([pd.DataFrame(rows), _from_kaggle()], ignore_index=True)
    matches = matches.assign(
        league="D1",
        match_date=pd.to_datetime(matches["match_date"]).dt.normalize(),
        home_team=matches["home_team"].map(lambda n: our_name(n, UNDERSTAT)),
        away_team=matches["away_team"].map(lambda n: our_name(n, UNDERSTAT)),
    )
    for column in ["home_goals", "away_goals", "season"]:
        matches[column] = matches[column].astype(int)
    for column in ["home_xg", "away_xg"]:
        matches[column] = matches[column].astype(float)
    return check(two_rows_per_match(matches, "understat_archive"))
