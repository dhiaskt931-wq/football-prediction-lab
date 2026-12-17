"""The common xG table: one row per team per match, whatever the source.

Part B only ever reads this table. A new xG source = one more function that
returns rows in this format.
"""

import pandas as pd

COLUMNS = [
    "source",  # where the xG comes from, e.g. "understat_archive"
    "source_match_id",
    "league",
    "season",
    "match_date",
    "team",  # our team names (src/data/team_names.py)
    "opponent",
    "is_home",
    "goals",
    "xg",
]


def two_rows_per_match(matches: pd.DataFrame, source: str) -> pd.DataFrame:
    """From one row per match (home_..., away_...) to one row per team."""
    rows = []
    for side, other in [("home", "away"), ("away", "home")]:
        rows.append(
            pd.DataFrame(
                {
                    "source": source,
                    "source_match_id": matches["source_match_id"].astype(str),
                    "league": matches["league"],
                    "season": matches["season"],
                    "match_date": matches["match_date"],
                    "team": matches[f"{side}_team"],
                    "opponent": matches[f"{other}_team"],
                    "is_home": side == "home",
                    "goals": matches[f"{side}_goals"],
                    "xg": matches[f"{side}_xg"],
                }
            )
        )
    table = pd.concat(rows, ignore_index=True)
    return table.sort_values(["match_date", "source_match_id", "is_home"],
                             ascending=[True, True, False], ignore_index=True)  # fmt: skip


def check(table: pd.DataFrame) -> pd.DataFrame:
    """Refuse a table that breaks the format, instead of failing later."""
    if list(table.columns) != COLUMNS:
        raise ValueError(f"Columns must be {COLUMNS}")
    if table[["source", "team", "match_date", "xg"]].isna().any().any():
        raise ValueError("source, team, match_date and xg must never be missing")
    if table.duplicated(["source", "team", "match_date"]).any():
        raise ValueError("A team can only play once per day and source")
    if (table["xg"] < 0).any():
        raise ValueError("xG can't be negative")
    return table
