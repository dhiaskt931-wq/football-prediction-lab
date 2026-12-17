"""The match table: results + odds + xG, one row per match, oldest first.

Run:  python -m src.pipeline.build_matches
"""

import pandas as pd

from src.config import PROCESSED_DIR
from src.data import football_data
from src.data.xg_sources import check, two_rows_per_match


def football_data_xg(matches: pd.DataFrame) -> pd.DataFrame:
    """football-data's own xG (2026/27 only so far), in the common format."""
    has_xg = matches[matches["fd_home_xg"].notna()]
    renamed = has_xg.rename(columns={"fd_home_xg": "home_xg", "fd_away_xg": "away_xg"})
    renamed = renamed.assign(
        source_match_id=renamed["match_date"].dt.strftime("%Y-%m-%d")
        + " " + renamed["home_team"] + " - " + renamed["away_team"]
    )  # fmt: skip
    return check(two_rows_per_match(renamed, "football_data"))


# Matches where the official result differs from what was played.
# The official result counts for the table, the xG is from the match as played.
KNOWN_SCORE_DIFFERENCES = {
    ("D1", 2024, "Union Berlin", "Bochum"): "Played 1-1, awarded 0-2 to Bochum "
    "(keeper hit by a lighter)",
}


def attach_xg(matches: pd.DataFrame, team_xg: pd.DataFrame, source: str) -> pd.DataFrame:
    """Add home_xg / away_xg from ONE source. Matches without it get NaN.

    Joined on season + home team + away team: in a league that pair meets
    only once per season. The dates of two sources can differ by a day
    (e.g. a late Friday game in another time zone), so they are only checked.
    """
    rows = team_xg[team_xg["source"] == source]
    home, away = rows[rows["is_home"]], rows[~rows["is_home"]]
    pairs = home.merge(away, on=["source_match_id", "league", "season"],
                       suffixes=("_h", "_a"), validate="one_to_one")  # fmt: skip
    pairs = pairs.rename(columns={
        "team_h": "home_team", "team_a": "away_team", "goals_h": "home_goals_check",
        "goals_a": "away_goals_check", "xg_h": "home_xg", "xg_a": "away_xg",
        "match_date_h": "xg_match_date",
    })  # fmt: skip
    keep = ["league", "season", "home_team", "away_team", "home_xg", "away_xg",
            "home_goals_check", "away_goals_check", "xg_match_date"]  # fmt: skip
    matches = matches.merge(pairs[keep], on=["league", "season", "home_team", "away_team"],
                            how="left", validate="one_to_one")  # fmt: skip
    days_apart = (matches["xg_match_date"] - matches["match_date"]).dt.days.abs()
    if (days_apart > 1).any():
        raise ValueError("Same match, but the sources' dates are more than 1 day apart")
    matches["xg_source"] = source
    return matches.drop(columns="xg_match_date")


def find_problems(matches: pd.DataFrame, expected_per_season: int = 306):
    """Matches missing xG or with a different score, and incomplete seasons."""
    known = matches.apply(
        lambda m: (m["league"], m["season"], m["home_team"], m["away_team"])
        in KNOWN_SCORE_DIFFERENCES,
        axis=1,
    )
    different = (matches["home_goals"] != matches["home_goals_check"]) | (
        matches["away_goals"] != matches["away_goals_check"]
    )
    missing = matches["home_xg"].isna() | matches["away_xg"].isna()
    problems = matches[missing | (different & ~known)]
    per_season = matches.groupby("season").size()
    return problems, per_season[per_season != expected_per_season]


def build(league: str, team_xg: pd.DataFrame, source: str) -> pd.DataFrame:
    """The match table for one league, sorted by date and kick-off."""
    matches = football_data.load_matches(league)
    matches = attach_xg(matches, team_xg, source)
    order = ["match_date", "kickoff_uk", "home_team"]
    return matches.sort_values(order, ignore_index=True, na_position="first")


def save(matches: pd.DataFrame, team_xg: pd.DataFrame, league: str) -> None:
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    matches.to_parquet(PROCESSED_DIR / f"matches_{league}.parquet", index=False)
    team_xg.to_parquet(PROCESSED_DIR / f"team_xg_{league}.parquet", index=False)


def load(league: str = "D1") -> tuple[pd.DataFrame, pd.DataFrame]:
    """The saved match table and common xG table."""
    return (
        pd.read_parquet(PROCESSED_DIR / f"matches_{league}.parquet"),
        pd.read_parquet(PROCESSED_DIR / f"team_xg_{league}.parquet"),
    )


def known_before(matches: pd.DataFrame, day) -> pd.DataFrame:
    """The time rule: only matches played on EARLIER days than `day`."""
    return matches[matches["match_date"] < pd.Timestamp(day)]
