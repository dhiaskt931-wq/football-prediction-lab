"""JSON files for my Football Analytics Dashboard (milestone 17).

Run after forecast and accuracy:  python -m src.pipeline.export
Writes exports/dashboard/<league>/: index.json, forecasts.json, teams.json, accuracy.json.
The xG calculator uses the files in exports/xg_model_a/ (milestone 7).

Forecasts only, no betting advice: every file says so in "notice".
"""

import json
import math
import re
import unicodedata
from datetime import date, datetime

import numpy as np
import pandas as pd

from src.config import LEAGUES, MODEL_VERSION, PROCESSED_DIR, REPORTS_DIR, ROOT
from src.data.football_data import current_season
from src.models.elo import elo_on, elo_timeline
from src.models.insights import form, luck_table, rating_history, team_matches
from src.pipeline import accuracy as accuracy_step
from src.pipeline.build_ratings import team_xg_for_ratings

FOLDER = ROOT / "exports" / "dashboard"
SCHEMA_VERSION = 2  # raise when a field is renamed or removed (the web app reads these names)
# 2: slug per team, Elo in the history, score_grid per match, graded matches
NOTICE = ("Forecasts and analysis only. This is a learning project and gives no betting advice. "
          "Bookmaker odds are used only as an accuracy benchmark.")  # fmt: skip
SOURCES = ["xG: archived Understat; football-data.co.uk xG (scaled to Understat's level) for 2026/27",
           "Results and odds: football-data.co.uk", "Schedule and cups: openfootball (CC0)",
           "Coach changes: Wikipedia (CC BY-SA 4.0)"]  # fmt: skip


def clean(value):
    """Plain JSON values: numbers rounded, NaN -> None, dates as ISO text."""
    if isinstance(value, dict):
        return {str(k): clean(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [clean(v) for v in value]
    if isinstance(value, (pd.Timestamp, datetime, date)):
        return value.isoformat()[:10]
    if isinstance(value, (np.bool_, bool)):
        return bool(value)
    if isinstance(value, (np.integer, int)):
        return int(value)
    if isinstance(value, (np.floating, float)):
        return None if math.isnan(value) else round(float(value), 4)
    return value


def slug(team: str) -> str:
    """URL-safe name: "M'gladbach" -> "mgladbach", "Bayern Munich" -> "bayern-munich"."""
    plain = unicodedata.normalize("NFKD", team).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", plain.lower().replace("'", "")).strip("-")


def header(league: str, season: int, data_until) -> dict:
    return {"schema_version": SCHEMA_VERSION, "model_version": MODEL_VERSION, "notice": NOTICE,
            "league": league, "season": f"{season}/{(season + 1) % 100:02d}",
            "data_until": data_until, "generated_on": date.today()}  # fmt: skip


def forecasts_file(league: str, season: int) -> dict:
    files = sorted((REPORTS_DIR / "forecasts").glob(f"{league}_{season}_md*.json"))
    if not files:
        return {"matchday": None, "matches": []}
    rows = json.loads(files[-1].read_text(encoding="utf8"))
    return {
        "matchday": rows[0]["matchday"],
        "made_on": max(r["made_on"] for r in rows),
        "matches": [{
            "home_team": r["home_team"], "away_team": r["away_team"], "planned_date": r["planned_date"],
            "expected_goals": {"home": r["home_xg"], "away": r["away_xg"]},
            "chances": {"home_win": r["p_home"], "draw": r["p_draw"], "away_win": r["p_away"],
                        "over_2_5": r["p_over_2_5"], "under_2_5": r["p_under_2_5"], "both_teams_score": r["p_btts"]},
            "likely_scores": [{"score": s, "chance": p} for s, p in r["likely_scores"]],
            "score_grid": r.get("score_grid"),  # [home goals 0-5][away goals 0-5]
            "why": r["why"],
        } for r in rows],
    }  # fmt: skip


def teams_file(matches, team_xg, season: int) -> dict:
    """Ratings now and over time, luck, form: one entry per team."""
    end = pd.read_parquet(PROCESSED_DIR / f"ratings_end_{matches['league'].iloc[0]}.parquet")
    this = matches[matches["season"] == season]
    teams = sorted(set(this["home_team"]) | set(this["away_team"]))
    last = this["match_date"].max() + pd.Timedelta(days=1)
    # start (before any match), every Monday, and today's ratings
    days = [this["match_date"].min()] + list(pd.date_range(this["match_date"].min(), last, freq="W-MON")) + [last]
    history = rating_history(matches, team_xg, end, sorted(set(days)), teams)
    timeline = elo_timeline(matches)
    history["elo"] = [elo_on(timeline, team, season, day) for team, day in zip(history["team"], history["day"])]
    now = history[history["day"] == last].set_index("team")
    long = team_matches(team_xg)
    luck, recent = luck_table(long, season), form(long, season)
    out = []
    for team in teams:
        h = history[history["team"] == team]
        out.append({
            "team": team,
            "slug": slug(team),
            "rating": {"elo": now.loc[team, "elo"],
                       "elo_rank": int(now["elo"].rank(ascending=False)[team]),"attack_pct": 100 * now.loc[team, "attack"], "defence_pct": 100 * now.loc[team, "defence"],
                       "attack_rank": int(now["attack"].rank(ascending=False)[team]),
                       "defence_rank": int(now["defence"].rank(ascending=False)[team])},
            "season": {k: luck.loc[team, k] for k in ["matches", "points", "xpoints", "goals", "xg", "conceded", "xg_against"]}
                      | {"points_minus_xpoints": luck.loc[team, "difference"], "table_rank": luck.loc[team, "table_rank"],
                         "xg_table_rank": luck.loc[team, "xg_table_rank"]},
            "form": {"season_xg_diff": recent.loc[team, "season_xg_diff"], "last_5_xg_diff": recent.loc[team, "last_5_xg_diff"]},
            "history": [{"date": d, "elo": e, "attack_pct": 100 * a, "defence_pct": 100 * f}
                        for d, e, a, f in zip(h["day"], h["elo"], h["attack"], h["defence"])],
        })  # fmt: skip
    return {"explain": {"elo": "Elo from results only (start 1500); a win against a strong team gains more",
                        "attack_pct": "% more xG created than the league average (negative = less)",
                        "defence_pct": "% less xG allowed than the league average (negative = more)",
                        "xpoints": "expected points from both teams' xG in each match",
                        "points_minus_xpoints": "above 0 = more points than the chances were worth"},
            "teams": out}  # fmt: skip


def accuracy_file(league: str, season: int) -> dict:
    folder = accuracy_step.FOLDER
    summary = json.loads((folder / f"{league}_{season}_summary.json").read_text(encoding="utf8"))
    days = pd.read_csv(folder / f"{league}_{season}_matchdays.csv")
    factors = pd.read_csv(REPORTS_DIR / f"15b_calibration_factor_{league}.csv")
    graded = pd.read_csv(folder / f"{league}_{season}_matches.csv")
    return {"explain": {"log_loss": "lower is better",
                        "model_better_by": "rival's log loss minus mine: above 0 = my model was better; "
                                           "only clear if low and high are on the same side of 0",
                        "kinds": "live = saved before the match day; reconstructed = walk-forward, never saved"},
            "season": summary,
            "matchdays": days.to_dict("records"),
            "matches": graded.to_dict("records"),
            "xg_calibration_factor": factors[["matchday", "factor", "paired", "goals_based", "weight_paired"]].to_dict("records")}  # fmt: skip


def write(path, payload) -> None:
    # allow_nan=False: the export fails loudly instead of writing invalid JSON
    path.write_text(json.dumps(clean(payload), indent=2, ensure_ascii=False, allow_nan=False), encoding="utf8")


def main() -> None:
    season = current_season()
    for league in LEAGUES:
        matches, team_xg, _ = team_xg_for_ratings(league)
        data_until = matches.loc[matches["season"] == season, "match_date"].max()
        head = header(league, season, data_until)
        folder = FOLDER / league
        folder.mkdir(parents=True, exist_ok=True)
        parts = {"forecasts": forecasts_file(league, season), "teams": teams_file(matches, team_xg, season),
                 "accuracy": accuracy_file(league, season)}  # fmt: skip
        for name, body in parts.items():
            write(folder / f"{name}.json", head | body)
        write(folder / "index.json", head | {
            "files": {name: f"{name}.json" for name in parts},
            "xg_calculator": "../../xg_model_a/ (full.json, simple.json, info.json; see its README)",
            "sources": SOURCES})  # fmt: skip
        print(f"{league}: dashboard files in exports/dashboard/{league}/ "
              f"(next matchday {parts['forecasts']['matchday']}, {len(parts['teams']['teams'])} teams)")


if __name__ == "__main__":
    main()
