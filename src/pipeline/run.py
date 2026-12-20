"""The whole pipeline in one command, for after every matchday.

    python -m src.pipeline.run            # normal run
    python -m src.pipeline.run --force    # rebuild everything, even without new results

Steps: download new results (football-data, at most every 12 h) -> ratings ->
pre-match predictions -> forecasts for the next matchday -> accuracy tracker ->
dashboard files.
The slow steps (ratings, predictions) are skipped when no new results came in.
Everything is written to logs/pipeline_<date>.log. Exit code 1 = something failed,
so Windows Task Scheduler shows the run as failed.

Forecasts only, no betting advice.
"""

import argparse
import hashlib
import json
import logging
import os
import sys
import time
import traceback
from datetime import date

import pandas as pd

from src import config
from src.config import LEAGUES, MODEL_VERSION, PROCESSED_DIR, ROOT, XG_SOURCES
from src.data.football_data import current_season
from src.data.matches import load
from src.data.xg_calibration import pick
from src.pipeline import accuracy, build_matches, build_predictions, build_ratings, export, forecast
from src.pipeline.build_ratings import team_xg_for_ratings

LOG_DIR = ROOT / "logs"
STATE = PROCESSED_DIR / "pipeline_state.json"
LOCK = LOG_DIR / "pipeline.lock"
LOCK_MAX_AGE_HOURS = 3  # an older lock is left over from a crashed run
log = logging.getLogger("pipeline")


class LogStream:
    """Sends the steps' print() output into the log as well."""

    def __init__(self, logger):
        self.logger, self.buffer = logger, ""

    def write(self, text):
        self.buffer += text
        while "\n" in self.buffer:
            line, self.buffer = self.buffer.split("\n", 1)
            if line.strip():
                self.logger.info("  " + line)

    def flush(self):
        pass


def fingerprint(league: str) -> str:
    """Changes whenever a result, an xG value or MODEL_VERSION changes."""
    matches, team_xg = load(league)
    keys = matches[["season", "match_date", "home_team", "away_team", "home_goals", "away_goals"]]
    xg = team_xg[["source", "season", "match_date", "team", "xg"]]
    text = f"model {MODEL_VERSION}\n" + keys.to_csv(index=False) + xg.to_csv(index=False)
    return hashlib.sha256(text.encode("utf8")).hexdigest()


def health(league: str, season: int, today: date | None = None) -> list[str]:
    """Warnings about the data. A warning does not stop the run."""
    today = pd.Timestamp(today or date.today())
    matches, team_xg, info = team_xg_for_ratings(league)
    this = matches[matches["season"] == season]
    warnings = []
    rows = pick(team_xg, XG_SOURCES)
    home = rows[rows["is_home"] & (rows["season"] == season)]
    has_xg = pd.MultiIndex.from_frame(this[["season", "home_team", "away_team"]]).isin(
        pd.MultiIndex.from_frame(home[["season", "team", "opponent"]]))  # fmt: skip
    if (~has_xg).any():
        missing = this.loc[~has_xg, ["match_date", "home_team", "away_team"]]
        warnings.append(f"{(~has_xg).sum()} played matches have no xG (the ratings skip them): "
                        + "; ".join(f"{d.date()} {h}-{a}" for d, h, a in missing.itertuples(index=False)))  # fmt: skip
    if this.duplicated(["home_team", "away_team"]).any():
        warnings.append("The same pairing appears twice in this season")
    if len(this) and (today - this["match_date"].max()).days > 14:
        warnings.append(f"Newest result is from {this['match_date'].max().date()}: winter break, "
                        "or football-data has not updated?")  # fmt: skip
    if not info["factor_low"] <= info["factor"] <= info["factor_high"]:
        warnings.append("xG calibration factor outside its own range: check the calibration")
    return warnings


def read_state() -> dict:
    return json.loads(STATE.read_text(encoding="utf8")) if STATE.exists() else {}


def needs_rebuild(state: dict, prints: dict, force: bool) -> bool:
    outputs = [PROCESSED_DIR / f"{name}_{league}.parquet" for league in LEAGUES
               for name in ["ratings", "ratings_end", "predictions"]]  # fmt: skip
    return force or state.get("fingerprints") != prints or not all(p.exists() for p in outputs)


def step(name, function) -> None:
    started = time.time()
    log.info(f"[{name}] start")
    stdout = sys.stdout
    sys.stdout = LogStream(log)
    try:
        function()
    finally:
        sys.stdout = stdout
    log.info(f"[{name}] done in {time.time() - started:.0f} s")


def take_lock() -> bool:
    if LOCK.exists() and (time.time() - LOCK.stat().st_mtime) / 3600 < LOCK_MAX_AGE_HOURS:
        return False
    LOCK.write_text(str(os.getpid()), encoding="utf8")
    return True


def setup_logging() -> None:
    LOG_DIR.mkdir(exist_ok=True)
    handlers = [logging.FileHandler(LOG_DIR / f"pipeline_{date.today().isoformat()}.log", encoding="utf8"),
                logging.StreamHandler(sys.__stdout__)]  # fmt: skip
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s",
                        datefmt="%H:%M:%S", handlers=handlers, force=True)  # fmt: skip


def run(force: bool = False) -> int:
    setup_logging()
    if not take_lock():
        log.error(f"Another run is still going ({LOCK}). Stopping.")
        return 1
    try:
        log.info(f"Pipeline start, leagues {LEAGUES}, force={force}")
        if config.UNDERSTAT_DOWNLOAD:  # backup source, off while Understat is offline
            from src.data import understat  # imported only when used

            step("understat", understat.download_all)
        step("matches", build_matches.main)
        prints = {league: fingerprint(league) for league in LEAGUES}
        state = read_state()
        if needs_rebuild(state, prints, force):
            step("ratings", build_ratings.main)
            step("predictions", build_predictions.main)
        else:
            log.info("No new results since the last run: ratings and predictions are up to date")
        season = current_season()
        for league in LEAGUES:
            for warning in health(league, season):
                log.warning(f"{league}: {warning}")
        step("forecast", forecast.main)
        step("accuracy", accuracy.main)
        step("export", export.main)
        STATE.write_text(json.dumps({"fingerprints": prints, "last_success": date.today().isoformat()},
                                    indent=2), encoding="utf8")  # fmt: skip
        log.info("Pipeline finished")
        return 0
    except Exception:
        log.error("Pipeline FAILED:\n" + traceback.format_exc())
        return 1
    finally:
        LOCK.unlink(missing_ok=True)


def main() -> None:
    parser = argparse.ArgumentParser(description="Update data, ratings, forecasts and the accuracy tracker.")
    parser.add_argument("--force", action="store_true", help="rebuild everything, even without new results")
    sys.exit(run(parser.parse_args().force))


if __name__ == "__main__":
    main()
