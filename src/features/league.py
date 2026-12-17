"""Who plays in the league each season, and who is new?"""

import pandas as pd


def teams_per_season(matches: pd.DataFrame) -> dict[int, set[str]]:
    home = matches.groupby("season")["home_team"].agg(set)
    away = matches.groupby("season")["away_team"].agg(set)
    return {season: home[season] | away[season] for season in home.index}


def newcomers(matches: pd.DataFrame, season: int) -> set[str]:
    """Teams that did not play in the league last season (promoted teams).

    In the first season of our data we can't know, so nobody counts as new.
    """
    teams = teams_per_season(matches)
    if season - 1 not in teams:
        return set()
    return teams[season] - teams[season - 1]


def relegated(matches: pd.DataFrame, season: int) -> set[str]:
    """Teams that played last season but not this one."""
    teams = teams_per_season(matches)
    return teams.get(season - 1, set()) - teams[season]


def newcomer_level(end_of_season: pd.DataFrame, matches: pd.DataFrame, season: int):
    """Starting level for promoted teams in `season`, using only past seasons.

    end_of_season: one row per (season, team) with the rating columns, as
    they were after that season's last match.
    Average of all earlier promoted teams after their first season. If there
    are none yet, the average of the teams that were just relegated.
    """
    earlier = []
    for past in range(min(teams_per_season(matches)), season):
        for team in newcomers(matches, past):
            earlier.append(end_of_season.loc[(past, team)])
    if earlier:
        return pd.DataFrame(earlier).mean()
    gone = [end_of_season.loc[(season - 1, t)] for t in relegated(matches, season)]
    return pd.DataFrame(gone).mean()
