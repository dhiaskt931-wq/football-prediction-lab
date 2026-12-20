"""Results and odds from football-data.co.uk, one CSV per league and season.

Run:  python -m src.data.football_data
Finished seasons are downloaded once. The current season again if the cached
file is older than 12 hours.
"""

import time
from datetime import date, datetime

import pandas as pd
import requests

from src.config import FIRST_SEASON, LEAGUES, RAW_DIR

CACHE_DIR = RAW_DIR / "football_data"
URL = "https://www.football-data.co.uk/mmz4281/{code}/{league}.csv"
MAX_AGE_HOURS = 12

# Our name <- football-data's column. Opening = "pre-closing" odds.
# h/d/a = home win / draw / away win, over/under = more/fewer than 2.5 goals.
ODDS_COLUMNS = {}
for ours, theirs in [("pin", "PS"), ("avg", "Avg"), ("max", "Max"), ("b365", "B365")]:
    for outcome, letter in [("h", "H"), ("d", "D"), ("a", "A")]:
        ODDS_COLUMNS[f"{ours}_open_{outcome}"] = f"{theirs}{letter}"
        ODDS_COLUMNS[f"{ours}_close_{outcome}"] = f"{theirs}C{letter}"
for ours, theirs in [("pin", "P"), ("avg", "Avg"), ("max", "Max"), ("b365", "B365")]:
    for outcome, sign in [("over", ">2.5"), ("under", "<2.5")]:
        ODDS_COLUMNS[f"{ours}_open_{outcome}"] = f"{theirs}{sign}"
        ODDS_COLUMNS[f"{ours}_close_{outcome}"] = f"{theirs}C{sign}"
# Before 2019/20 the market average and maximum had other names (Betbrain)
OLD_NAMES = {
    "BbAvH": "AvgH", "BbAvD": "AvgD", "BbAvA": "AvgA",
    "BbMxH": "MaxH", "BbMxD": "MaxD", "BbMxA": "MaxA",
    "BbAv>2.5": "Avg>2.5", "BbAv<2.5": "Avg<2.5",
    "BbMx>2.5": "Max>2.5", "BbMx<2.5": "Max<2.5",
}  # fmt: skip


def current_season(today: date | None = None) -> int:
    today = today or date.today()
    return today.year if today.month >= 7 else today.year - 1


def season_code(season: int) -> str:
    """2026 -> "2627"."""
    return f"{season % 100:02d}{(season + 1) % 100:02d}"


def download(league: str, season: int) -> None:
    path = CACHE_DIR / league / f"{season_code(season)}.csv"
    if path.exists():
        age_hours = (time.time() - path.stat().st_mtime) / 3600
        if season < current_season() or age_hours < MAX_AGE_HOURS:
            return
    url = URL.format(code=season_code(season), league=league)
    response = requests.get(url, timeout=60, headers={"User-Agent": "Mozilla/5.0"})
    response.raise_for_status()
    if not response.content.lstrip(b"\xef\xbb\xbf").startswith(b"Div,"):
        raise ValueError(f"{url} did not return a football-data CSV")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(response.content)
    time.sleep(2)  # be gentle


def download_all() -> None:
    for league in LEAGUES:
        for season in range(FIRST_SEASON, current_season() + 1):
            download(league, season)


def parse_dates(text: pd.Series) -> pd.Series:
    """Day first. Older files write 01/09/17, newer ones 01/09/2017."""
    long = pd.to_datetime(text, format="%d/%m/%Y", errors="coerce")
    short = pd.to_datetime(text, format="%d/%m/%y", errors="coerce")
    dates = long.fillna(short)
    if dates.isna().any():
        raise ValueError(f"Unknown date format: {text[dates.isna()].iloc[0]!r}")
    return dates


def parse(raw: pd.DataFrame, season: int) -> pd.DataFrame:
    """One football-data CSV -> our column names."""
    raw = raw.dropna(how="all").rename(columns=OLD_NAMES)
    raw = raw[raw["HomeTeam"].notna()]
    matches = pd.DataFrame(
        {
            "league": raw["Div"],
            "season": season,
            "match_date": parse_dates(raw["Date"]),
            # UK time; missing before 2019/20
            "kickoff_uk": raw["Time"] if "Time" in raw else None,
            "home_team": raw["HomeTeam"],
            "away_team": raw["AwayTeam"],
            "home_goals": raw["FTHG"].astype(int),
            "away_goals": raw["FTAG"].astype(int),
            "fd_home_xg": raw.get("HxG"),
            "fd_away_xg": raw.get("AxG"),
        }
    )
    for ours, theirs in ODDS_COLUMNS.items():
        matches[ours] = pd.to_numeric(raw[theirs], errors="coerce") if theirs in raw else float("nan")  # fmt: skip
    return matches.reset_index(drop=True)


def load_matches(league: str) -> pd.DataFrame:
    seasons = []
    for season in range(FIRST_SEASON, current_season() + 1):
        path = CACHE_DIR / league / f"{season_code(season)}.csv"
        seasons.append(parse(pd.read_csv(path, encoding="utf-8-sig"), season))
    return pd.concat(seasons, ignore_index=True)


if __name__ == "__main__":
    download_all()
    print("done")
