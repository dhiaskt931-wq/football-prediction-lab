"""Pre-match Elo and xG ratings for every match.

Run after build_matches:  python -m src.pipeline.build_ratings
"""

from src.config import LEAGUES, PROCESSED_DIR
from src.data import matches as match_data
from src.models.elo import elo_ratings
from src.models.xg_ratings import xg_ratings


def main() -> None:
    for league in LEAGUES:
        matches, team_xg = match_data.load(league)
        elo, _ = elo_ratings(matches)
        # 2026/27: the xG source is decided at milestone 14, so no xG ratings yet
        xg, _ = xg_ratings(matches[matches["season"] < 2026], team_xg)
        keys = matches[["league", "season", "match_date", "home_team", "away_team"]]
        table = keys.join(elo).join(xg)
        table.to_parquet(PROCESSED_DIR / f"ratings_{league}.parquet", index=False)
        print(f"{league}: ratings for {len(table)} matches")


if __name__ == "__main__":
    main()
