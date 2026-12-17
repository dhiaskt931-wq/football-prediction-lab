"""Download new data and build the match + xG tables.

Run:  python -m src.pipeline.build_matches
"""

import pandas as pd

from src.config import LEAGUES
from src.data import football_data, matches, understat_archive

XG_SOURCE = "understat_archive"  # the source the ratings use for now


def main() -> None:
    football_data.download_all()
    for league in LEAGUES:
        if league != "D1":
            raise NotImplementedError("Archived Understat xG is only loaded for D1")
        results = football_data.load_matches(league)
        team_xg = pd.concat(
            [
                understat_archive.load_team_xg(include_partial_2026=True),
                matches.football_data_xg(results),
            ],
            ignore_index=True,
        )
        table = matches.build(league, team_xg, XG_SOURCE)
        problems, short = matches.find_problems(table[table["season"] < 2026])
        print(f"{league}: {len(table)} matches, {len(problems)} problems before 2026/27")
        if len(short):
            print("Seasons without 306 matches:", short.to_dict())
        matches.save(table, team_xg, league)


if __name__ == "__main__":
    main()
