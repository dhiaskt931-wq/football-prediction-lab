"""Pre-match Elo and xG ratings for every match, plus ratings after each season.

Run after build_matches:  python -m src.pipeline.build_ratings
"""

import json

import pandas as pd

from src.pipeline.rounding import CSV_FLOAT, rounded
from src.config import LEAGUES, PROCESSED_DIR, REPORTS_DIR, XG_CALIBRATION, XG_SOURCES
from src.data import fixtures
from src.data import matches as match_data
from src.data.xg_calibration import add_scaled
from src.models.elo import elo_ratings
from src.models.xg_ratings import xg_ratings


def team_xg_for_ratings(league: str):
    """The common xG table plus the scaled new source (milestones 13 and 15b).

    info: the shared-matches comparison, plus "schedule": the factor per match day.
    """
    matches, team_xg = match_data.load(league)
    team_xg, info, schedule = add_scaled(team_xg, XG_CALIBRATION["old"], XG_CALIBRATION["new"])
    return matches, team_xg, info | {"schedule": schedule}


def factor_log(matches, schedule, league: str) -> pd.DataFrame:
    """The factor per matchday (first day of each matchday), for the reports."""
    season = int(matches["season"].max())
    plan = fixtures.parse(fixtures.download(league, season), league, season)
    played = matches[matches["season"] == season].merge(plan[["home_team", "away_team", "matchday"]],
                                                          on=["home_team", "away_team"])  # fmt: skip
    first_day = played.groupby("matchday")["match_date"].min()
    log = schedule.copy()
    log["matchday"] = log["day"].map(lambda d: int(first_day[first_day <= d].index.max()))
    return log.groupby("matchday").first().reset_index()


def main() -> None:
    for league in LEAGUES:
        matches, team_xg, info = team_xg_for_ratings(league)
        schedule = info.pop("schedule")
        path = REPORTS_DIR / f"13_xg_calibration_{league}.json"
        path.write_text(json.dumps(rounded(info), indent=2), encoding="utf8")
        log = factor_log(matches, schedule, league)
        log.to_csv(REPORTS_DIR / f"15b_calibration_factor_{league}.csv", index=False, float_format=CSV_FLOAT)
        last = log.iloc[-1]
        print(f"{league}: football-data xG factor: shared matches {info['factor']:.3f}, "
              f"now {last['factor']:.3f} (matchday {last['matchday']}, goals-based {last['goals_based']:.3f}, "
              f"weight of shared matches {last['weight_paired']:.0%})")  # fmt: skip
        elo, _ = elo_ratings(matches)
        xg, end = xg_ratings(matches, team_xg, source=XG_SOURCES)
        keys = matches[["league", "season", "match_date", "home_team", "away_team"]]
        table = keys.join(elo).join(xg)
        table.to_parquet(PROCESSED_DIR / f"ratings_{league}.parquet", index=False)
        end.to_parquet(PROCESSED_DIR / f"ratings_end_{league}.parquet", index=False)
        print(f"{league}: ratings for {len(table)} matches, xG ratings for {xg['pred_home_xg'].notna().sum()}")


if __name__ == "__main__":
    main()
