"""Late-season motivation from the league table BEFORE the match day."""

import numpy as np
import pandas as pd

GAMES_PER_SEASON = 34
# Places that matter in the Bundesliga: 1 title, 4 Champions League,
# 6 Europe, 15 last safe place (16 = relegation play-off, 17-18 down)
LINES = [1, 4, 6, 15]


def table_before(season_matches: pd.DataFrame, day) -> pd.DataFrame:
    """Points, goal difference and games played from matches before `day`."""
    played = season_matches[season_matches["match_date"] < day]
    teams = sorted(set(season_matches["home_team"]) | set(season_matches["away_team"]))
    table = pd.DataFrame(0, index=teams, columns=["points", "goal_diff", "played"])
    for side, other in [("home", "away"), ("away", "home")]:
        gf, ga = played[f"{side}_goals"], played[f"{other}_goals"]
        points = np.select([gf > ga, gf == ga], [3, 1], 0)
        table["points"] += pd.Series(points, index=played.index).groupby(played[f"{side}_team"]).sum().reindex(teams, fill_value=0)  # fmt: skip
        table["goal_diff"] += (gf - ga).groupby(played[f"{side}_team"]).sum().reindex(teams, fill_value=0)  # fmt: skip
        table["played"] += played.groupby(f"{side}_team").size().reindex(teams, fill_value=0)
    table = table.sort_values(["points", "goal_diff"], ascending=False)
    table["position"] = np.arange(1, len(table) + 1)
    return table


def something_to_play_for(table: pd.DataFrame, team: str) -> bool:
    """Can the team still move across a line above it, or fall below one?

    Rough rule: a line is still open if the point gap to the team on the other
    side of it is at most 3 points per game left (theirs or ours).
    """
    me = table.loc[team]
    left = GAMES_PER_SEASON - table["played"]
    max_points = table["points"] + 3 * left
    for line in LINES:
        if me["position"] > line:  # can we still climb to this place?
            rival = table[table["position"] == line].iloc[0]
            if max_points[team] >= rival["points"]:
                return True
        else:  # can the team just below the line still catch us?
            below = table[table["position"] == line + 1]
            if len(below) and max_points[below.index[0]] >= me["points"]:
                return True
    return False


def add_motivation(matches: pd.DataFrame, last_games: int = 8) -> pd.DataFrame:
    """Per side: 1 if in the last `last_games` games nothing is left to play for."""
    out = {"home_nothing_left": [], "away_nothing_left": []}
    for season, this in matches.groupby("season", sort=False):
        for day, games in this.groupby("match_date", sort=True):
            table = table_before(this, day)
            for _, m in games.iterrows():
                for side in ["home", "away"]:
                    team = m[f"{side}_team"]
                    late = GAMES_PER_SEASON - table.loc[team, "played"] <= last_games
                    out[f"{side}_nothing_left"].append(late and not something_to_play_for(table, team))
    order = matches.sort_values(["season", "match_date"]).index
    return matches.assign(**{k: pd.Series(v, index=order) for k, v in out.items()})
