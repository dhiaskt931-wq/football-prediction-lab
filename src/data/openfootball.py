"""Reading openfootball text files (public domain, CC0).

The files list days ("Sat Aug 29") and under each day the matches.
Only the first date of a season carries the year, so the year is worked out:
July-December = the season's first year, January-June = the second.
"""

import re
from datetime import date

import pandas as pd

from src.data.team_names import OPENFOOTBALL

MONTHS = {m: i for i, m in enumerate(
    ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"], 1)}  # fmt: skip
DAY_LINE = re.compile(r"^\s*(Mon|Tue|Wed|Thu|Fri|Sat|Sun) ([A-Z][a-z]{2}) (\d{1,2})\b")
# Longest names first, so "1. FC Union Berlin" is found before "Union Berlin"
TEAM = re.compile("|".join(re.escape(n) for n in sorted(OPENFOOTBALL, key=len, reverse=True)))
SCORE = re.compile(r"\b(\d+)-(\d+)\b")


def dated_lines(text: str, start_year: int):
    """Every line with the day it belongs to (None before the first day).

    A line that starts with a day gets that day, and the day is cut off.
    """
    day = None
    for line in text.splitlines():
        found = DAY_LINE.match(line)
        if found:
            month, number = MONTHS[found.group(2)], int(found.group(3))
            day = pd.Timestamp(date(start_year if month >= 7 else start_year + 1, month, number))
            line = line[found.end():]
        yield day, line


def teams_and_score(line: str):
    """([home, away] in our names, (home goals, away goals) or None)."""
    teams = [OPENFOOTBALL[t] for t in TEAM.findall(line)]
    score = SCORE.search(TEAM.sub("", line))
    return teams, (int(score.group(1)), int(score.group(2))) if score else None
