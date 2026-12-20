"""Download Understat shots and cache them, one file per match.

BACKUP SOURCE, OFF BY DEFAULT: Understat has been offline since 2 November 2026.
This downloader is kept for when it comes back. It only runs when
UNDERSTAT_DOWNLOAD = True in src/config.py; the pipeline checks the same flag.

Run:  python -m src.data.understat      (at most once or twice a day!)
Only matches that are not cached yet are downloaded.

We use soccerdata for the download, but parse the shots ourselves, because
soccerdata 2026.43 drops "lastAction" and turns penalties into missing values.
"""

import io
import json
import time
from html import unescape
from pathlib import Path

import pandas as pd
import soccerdata as sd

from src import config
from src.config import LEAGUES, RAW_DIR, UNDERSTAT_LEAGUES, UNDERSTAT_SEASONS

CACHE_DIR = RAW_DIR / "understat"
SHOTS_FILE = CACHE_DIR / "shots.parquet"
DELAY_SECONDS = 3


class UnderstatUnavailable(RuntimeError):
    """Understat answered, but not with data (e.g. the maintenance page)."""


def check_is_json(payload: bytes, url: str) -> None:
    """The maintenance page arrives with status 200, so look at the content."""
    try:
        data = json.loads(payload)
    except ValueError:
        data = None
    if not isinstance(data, dict) or not data:
        raise UnderstatUnavailable(f"No JSON data from {url}. Try again later.")


class GentleUnderstat(sd.Understat):
    """soccerdata's reader + a pause per request + a check before caching."""

    def _request_api(self, url: str, filepath: Path | None = None, no_cache=False):
        if filepath is not None and filepath.exists() and not no_cache:
            return filepath.open("rb")
        time.sleep(DELAY_SECONDS)
        # no filepath -> soccerdata downloads without saving
        payload = super()._request_api(url, None, no_cache=True).read()
        check_is_json(payload, url)
        if filepath is not None:
            filepath.parent.mkdir(parents=True, exist_ok=True)
            filepath.write_bytes(payload)
        return io.BytesIO(payload)


def parse_shots(shots_data: dict, match: dict) -> list[dict]:
    """Turn Understat's {"h": [...], "a": [...]} into one flat row per shot."""
    rows = []
    for side in ("h", "a"):
        for s in shots_data[side]:
            rows.append(
                {
                    **match,
                    "shot_id": int(s["id"]),
                    "minute": int(s["minute"]),
                    "team": unescape(s[f"{side}_team"]),
                    "is_home": side == "h",
                    "player": unescape(s["player"]),
                    # 0..1 of pitch length / width, the goal centre is (1, 0.5)
                    "x": float(s["X"]),
                    "y": float(s["Y"]),
                    "body_part": s["shotType"],
                    "situation": s["situation"],
                    "last_action": s["lastAction"],
                    "understat_xg": float(s["xG"]),
                    "post_result": s["result"],
                    "is_goal": s["result"] == "Goal",  # "OwnGoal" is not a goal shot
                }
            )
    return rows


class UnderstatDisabled(RuntimeError):
    """The downloader is switched off (UNDERSTAT_DOWNLOAD = False)."""


def download_all() -> pd.DataFrame:
    if not config.UNDERSTAT_DOWNLOAD:
        raise UnderstatDisabled("The Understat downloader is off. Set UNDERSTAT_DOWNLOAD = True in "
                                "src/config.py once Understat is back online.")  # fmt: skip
    reader = GentleUnderstat(
        leagues=[UNDERSTAT_LEAGUES[code] for code in LEAGUES],
        seasons=UNDERSTAT_SEASONS,
        data_dir=CACHE_DIR,
    )
    schedule = reader.read_schedule(include_matches_without_data=False)
    schedule = schedule.reset_index().sort_values("date")
    print(f"{len(schedule)} played matches", flush=True)

    rows = []
    for i, m in enumerate(schedule.itertuples(), start=1):
        data = reader._read_match(m.url, m.game_id)
        if data is None:
            raise UnderstatUnavailable(f"Could not load match {m.game_id}")
        match = {
            "match_id": m.game_id,
            "match_date": m.date,
            "league": m.league,
            "season": m.season,
        }
        rows.extend(parse_shots(data["shotsData"], match))
        if i % 50 == 0:
            print(f"{i}/{len(schedule)} matches", flush=True)

    shots = pd.DataFrame(rows)
    shots.to_parquet(SHOTS_FILE, index=False)
    return shots


def load_shots() -> pd.DataFrame:
    """All cached Understat shots as one table, oldest match first."""
    if not SHOTS_FILE.exists():
        raise FileNotFoundError("No shots yet. Run: python -m src.data.understat")
    shots = pd.read_parquet(SHOTS_FILE)
    return shots.sort_values(["match_date", "match_id", "minute"], ignore_index=True)


if __name__ == "__main__":
    try:
        print(f"Saved {len(download_all())} shots")
    except UnderstatDisabled as error:
        raise SystemExit(str(error)) from None
