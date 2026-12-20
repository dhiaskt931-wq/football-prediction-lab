"""The season's schedule (openfootball, CC0): which matches are still to come.

Unplayed matchdays only have a planned date (usually the Saturday), the exact
kick-off days are set a few weeks before. For the forecasts that is close enough.
"""

import re
import time

import pandas as pd
import requests

from src.config import RAW_DIR
from src.data.openfootball import dated_lines, teams_and_score

FOLDER = RAW_DIR / "openfootball" / "schedule"
URLS = {"D1": "https://raw.githubusercontent.com/openfootball/deutschland/master/{name}/1-bundesliga.txt"}
MAX_AGE_HOURS = 12
MATCHDAY = re.compile(r"Matchday (\d+)")
KEYS = ["season", "home_team", "away_team"]


def season_name(season: int) -> str:
    return f"{season}-{(season + 1) % 100:02d}"  # 2026 -> "2026-27"


def download(league: str, season: int) -> str:
    """The schedule text, downloaded at most every MAX_AGE_HOURS hours."""
    path = FOLDER / league / f"{season_name(season)}.txt"
    if not path.exists() or (time.time() - path.stat().st_mtime) / 3600 > MAX_AGE_HOURS:
        response = requests.get(URLS[league].format(name=season_name(season)), timeout=60)
        response.raise_for_status()
        if "Matchday" not in response.text:
            raise ValueError("The download is not an openfootball schedule")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(response.text, encoding="utf8")
    return path.read_text(encoding="utf8")


def parse(text: str, league: str, season: int) -> pd.DataFrame:
    rows, matchday = [], None
    for day, line in dated_lines(text, season):
        found = MATCHDAY.search(line)
        if line.lstrip().startswith("▪") and found:
            matchday = int(found.group(1))
            continue
        teams, score = teams_and_score(line)
        if len(teams) != 2 or day is None or matchday is None:
            continue
        rows.append({"league": league, "season": season, "matchday": matchday,
                     "planned_date": day, "home_team": teams[0], "away_team": teams[1]})  # fmt: skip
    table = pd.DataFrame(rows)
    if table.duplicated(KEYS).any():
        raise ValueError("A pairing appears twice in the schedule")
    return table


def next_matchday(schedule: pd.DataFrame, matches: pd.DataFrame) -> pd.DataFrame:
    """The fixtures of the first matchday that is not fully in our results.

    Only its matches without a result are returned.
    """
    played = pd.MultiIndex.from_frame(matches[KEYS])
    open_ = schedule[~pd.MultiIndex.from_frame(schedule[KEYS]).isin(played)]
    if open_.empty:
        return open_
    return open_[open_["matchday"] == open_["matchday"].min()].reset_index(drop=True)
