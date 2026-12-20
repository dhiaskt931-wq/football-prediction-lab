"""Bundesliga coach changes from Wikipedia's season pages.

Source: the "Managerial changes" table of en.wikipedia.org/wiki/<season>_Bundesliga
(text under CC BY-SA 4.0), cached in data/raw/wikipedia/.
"""

import io
import re
import time

import pandas as pd
import requests

from src.config import RAW_DIR
from src.data.team_names import WIKIPEDIA

FOLDER = RAW_DIR / "wikipedia"
URL = "https://en.wikipedia.org/api/rest_v1/page/html/{start}%E2%80%93{end:02d}_Bundesliga"
HEADERS = {"User-Agent": "football-prediction-lab/0.1 (student learning project; python)"}
FOOTNOTE = re.compile(r"\[.*?\]")


def download(season: int, max_age_hours: float = 24 * 7) -> str:
    """One season page. Past seasons are downloaded once, the current one weekly."""
    path = FOLDER / f"bundesliga_{season}.html"
    if not path.exists() or (time.time() - path.stat().st_mtime) / 3600 > max_age_hours:
        response = requests.get(URL.format(start=season, end=(season + 1) % 100), headers=HEADERS, timeout=60)
        response.raise_for_status()
        FOLDER.mkdir(parents=True, exist_ok=True)
        path.write_text(response.text, encoding="utf8")
        time.sleep(5)  # be gentle, Wikipedia limits fast requests
    return path.read_text(encoding="utf8")


def parse(html: str, season: int) -> pd.DataFrame:
    tables = [t for t in pd.read_html(io.StringIO(html))
              if "outgoing" in " ".join(map(str, t.columns)).lower()]  # fmt: skip
    if len(tables) != 1:
        raise ValueError(f"{season}: expected one managerial changes table, found {len(tables)}")
    t = tables[0]
    t.columns = [" ".join(dict.fromkeys(map(str, c))) for c in t.columns]  # ('Team','Team') -> 'Team'
    clean = lambda s: s.astype(str).str.replace(FOOTNOTE, "", regex=True).str.strip()  # noqa: E731
    out = pd.DataFrame({
        "season": season,
        "team": clean(t["Team"]).map(WIKIPEDIA),
        "outgoing": clean(t["Outgoing"]),
        "manner": clean(t["Manner"]),
        "left_on": pd.to_datetime(clean(t["Exit date Departed on"]), format="%d %B %Y"),
        "position": clean(t["Position in table"]),
        "incoming": clean(t["Incoming"]),
        "arrived_on": pd.to_datetime(clean(t["Incoming date Arrived on"]), format="%d %B %Y"),
    })  # fmt: skip
    if out["team"].isna().any():
        raise ValueError(f"{season}: unknown team names {set(t.loc[out['team'].isna(), 'Team'])}")
    return out


def load_changes(seasons) -> pd.DataFrame:
    """Every coach change, plus `in_season` (not pre-season) and `interim` flags."""
    table = pd.concat([parse(download(s), s) for s in seasons], ignore_index=True)
    table["in_season"] = table["position"].str.lower() != "pre-season"
    table["interim"] = table["outgoing"].str.contains("interim|caretaker", case=False)
    return table.sort_values("left_on", ignore_index=True)


def in_season_events(changes: pd.DataFrame, merge_days: int = 30) -> pd.DataFrame:
    """In-season coach changes, one event per real change.

    A sacking followed by an interim coach and then a permanent one is ONE
    change: the end of an interim spell within `merge_days` is not a new event.
    """
    rows = changes[changes["in_season"]].copy()
    rows = rows[~rows["interim"]]
    rows["gap"] = rows.groupby(["season", "team"])["left_on"].diff().dt.days
    return rows[~(rows["gap"] <= merge_days)].drop(columns="gap").reset_index(drop=True)
