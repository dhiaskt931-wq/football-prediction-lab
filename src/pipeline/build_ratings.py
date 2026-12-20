"""Pre-match Elo and xG ratings for every match, plus ratings after each season.

Run after build_matches:  python -m src.pipeline.build_ratings
"""

import json

from src.config import LEAGUES, PROCESSED_DIR, REPORTS_DIR, XG_CALIBRATION, XG_SOURCES
from src.data import matches as match_data
from src.data.xg_calibration import add_scaled
from src.models.elo import elo_ratings
from src.models.xg_ratings import xg_ratings


def team_xg_for_ratings(league: str):
    """The common xG table plus the scaled new source (milestone 13)."""
    matches, team_xg = match_data.load(league)
    team_xg, info = add_scaled(team_xg, XG_CALIBRATION["old"], XG_CALIBRATION["new"])
    return matches, team_xg, info


def main() -> None:
    for league in LEAGUES:
        matches, team_xg, info = team_xg_for_ratings(league)
        path = REPORTS_DIR / f"13_xg_calibration_{league}.json"
        path.write_text(json.dumps(info, indent=2), encoding="utf8")
        print(f"{league}: football-data xG x {info['factor']:.3f} "
              f"(range {info['factor_low']:.3f}-{info['factor_high']:.3f})")  # fmt: skip
        elo, _ = elo_ratings(matches)
        xg, end = xg_ratings(matches, team_xg, source=XG_SOURCES)
        keys = matches[["league", "season", "match_date", "home_team", "away_team"]]
        table = keys.join(elo).join(xg)
        table.to_parquet(PROCESSED_DIR / f"ratings_{league}.parquet", index=False)
        end.to_parquet(PROCESSED_DIR / f"ratings_end_{league}.parquet", index=False)
        print(f"{league}: ratings for {len(table)} matches, xG ratings for {xg['pred_home_xg'].notna().sum()}")


if __name__ == "__main__":
    main()
