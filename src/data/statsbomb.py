"""Download StatsBomb open-data shots and cache them, one file per season.

Run:  python -m src.data.statsbomb
Safe to stop and restart: only matches that are not cached yet are downloaded.
"""

import json
import time
import warnings
from concurrent.futures import ThreadPoolExecutor

import pandas as pd
import requests
from statsbombpy import sb
from statsbombpy.api_client import NoAuthWarning

from src.config import RAW_DIR

warnings.filterwarnings("ignore", category=NoAuthWarning)

SHOTS_DIR = RAW_DIR / "statsbomb" / "shots"
WORKERS = 4  # parallel downloads; kept low to be gentle


def _name(obj: dict | None) -> str | None:
    """StatsBomb stores categories as {"id": 40, "name": "Right Foot"}."""
    return obj["name"] if obj else None


def parse_shots(events: list[dict], match: dict) -> list[dict]:
    """Turn the events of one match into one flat row per shot.

    Columns starting with "post_" are only known AFTER the ball was hit.
    They must never be model features.
    """
    by_id = {e["id"]: e for e in events}
    rows = []
    for e in events:
        if e["type"]["name"] != "Shot":
            continue
        shot = e["shot"]
        # The pass that led to the shot (missing for e.g. solo runs, rebounds)
        assist = by_id.get(shot.get("key_pass_id"), {}).get("pass", {})
        rows.append(
            {
                "match_id": match["match_id"],
                "match_date": match["match_date"],
                "competition": match["competition"]["competition_name"],
                "season": match["season"]["season_name"],
                "gender": match["home_team"]["home_team_gender"],
                "shot_id": e["id"],
                "period": e["period"],  # 5 = penalty shoot-out
                "minute": e["minute"],
                "second": e["second"],
                "team": e["team"]["name"],
                "player": _name(e.get("player")),
                # Pitch is 120 x 80, the goal centre is at (120, 40)
                "x": e["location"][0],
                "y": e["location"][1],
                "shot_type": _name(shot["type"]),
                "play_pattern": _name(e["play_pattern"]),
                "body_part": _name(shot["body_part"]),
                "technique": _name(shot["technique"]),
                # StatsBomb only writes these when they are true
                "under_pressure": e.get("under_pressure", False),
                "first_time": shot.get("first_time", False),
                "one_on_one": shot.get("one_on_one", False),
                "open_goal": shot.get("open_goal", False),
                "aerial_won": shot.get("aerial_won", False),
                "follows_dribble": shot.get("follows_dribble", False),
                "has_assist": bool(assist),
                "assist_height": _name(assist.get("height")),
                "assist_technique": _name(assist.get("technique")),
                "assist_type": _name(assist.get("type")),
                "assist_cross": assist.get("cross", False),
                "assist_cut_back": assist.get("cut_back", False),
                "assist_through_ball": assist.get("through_ball", False),
                # List of visible players; None if not recorded (penalties)
                "freeze_frame": json.dumps(shot["freeze_frame"])
                if "freeze_frame" in shot
                else None,
                "statsbomb_xg": shot["statsbomb_xg"],
                "post_outcome": shot["outcome"]["name"],
                "post_end_location": json.dumps(shot.get("end_location")),
                "post_deflected": shot.get("deflected", False),
                "is_goal": shot["outcome"]["name"] == "Goal",
            }
        )
    return rows


def _with_retry(fetch, *args, attempts: int = 4):
    for attempt in range(attempts):
        try:
            return fetch(*args, fmt="dict")
        except (requests.ConnectionError, requests.Timeout, ValueError):
            if attempt == attempts - 1:
                raise
            time.sleep(2**attempt)


def _download_match(match: dict) -> list[dict]:
    events = _with_retry(sb.events, match["match_id"])
    return parse_shots(list(events.values()), match)


def download_season(competition_id: int, season_id: int) -> int:
    """Download the matches we don't have yet. Returns how many were new."""
    path = SHOTS_DIR / f"{competition_id}_{season_id}.parquet"
    cached = pd.read_parquet(path) if path.exists() else pd.DataFrame()
    have = set(cached["match_id"]) if len(cached) else set()

    matches = _with_retry(sb.matches, competition_id, season_id).values()
    missing = [m for m in matches if m["match_id"] not in have]
    if not missing:
        return 0

    with ThreadPoolExecutor(WORKERS) as pool:
        rows = [row for shots in pool.map(_download_match, missing) for row in shots]

    result = pd.concat([cached, pd.DataFrame(rows)], ignore_index=True)
    path.parent.mkdir(parents=True, exist_ok=True)
    # Write to a temp file first, so stopping midway can't leave a broken cache
    tmp = path.with_suffix(".tmp")
    result.to_parquet(tmp, index=False)
    tmp.replace(path)
    return len(missing)


def download_all() -> None:
    competitions = sb.competitions()
    for i, c in enumerate(competitions.itertuples(), start=1):
        new = download_season(c.competition_id, c.season_id)
        print(
            f"[{i}/{len(competitions)}] {c.competition_name} {c.season_name}: "
            f"{new} new matches",
            flush=True,
        )


def load_shots() -> pd.DataFrame:
    """All cached StatsBomb shots as one table, oldest match first."""
    files = sorted(SHOTS_DIR.glob("*.parquet"))
    if not files:
        raise FileNotFoundError("No shots yet. Run: python -m src.data.statsbomb")
    shots = pd.concat([pd.read_parquet(f) for f in files], ignore_index=True)
    shots["match_date"] = pd.to_datetime(shots["match_date"])
    return shots.sort_values(
        ["match_date", "match_id", "period", "minute", "second"], ignore_index=True
    )


def drop_shootouts(shots: pd.DataFrame) -> pd.DataFrame:
    """Remove penalty shoot-outs (period 5). Use this for ALL training data.

    Normal penalties during the match stay in.
    """
    return shots[shots["period"] != 5].reset_index(drop=True)


if __name__ == "__main__":
    download_all()
