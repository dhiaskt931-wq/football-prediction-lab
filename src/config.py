"""Project-wide settings. Change leagues or folders here, nowhere else."""

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

DATA_DIR = ROOT / "data"
RAW_DIR = DATA_DIR / "raw"  # downloaded files, never edited by hand
PROCESSED_DIR = DATA_DIR / "processed"  # cleaned tables built from raw
REPORTS_DIR = ROOT / "reports"

# football-data.co.uk codes. Later: ["D1", "E0", "SP1", "I1", "F1"]
LEAGUES = ["D1"]

# The same leagues as they are called in the soccerdata library
UNDERSTAT_LEAGUES = {
    "D1": "GER-Bundesliga",
    "E0": "ENG-Premier League",
    "SP1": "ESP-La Liga",
    "I1": "ITA-Serie A",
    "F1": "FRA-Ligue 1",
}
# Full form on purpose: "2021" could mean 2020/21 or 2021/22
UNDERSTAT_SEASONS = [f"{y}-{y + 1}" for y in range(2021, 2027)]  # 2021/22 - 2026/27

# Seasons are named by the year they start in: 2017 = 2017/18
FIRST_SEASON = 2017

# xG for the ratings, in priority order (milestone 13, see reports/13_xg_calibration.json):
# archived Understat where it exists, then football-data's xG scaled to Understat's level
XG_SOURCES = ["understat_archive", "football_data_scaled"]
XG_CALIBRATION = {"old": "understat_archive", "new": "football_data"}

# Raise this number whenever the model or calibration logic changes: the pipeline
# then rebuilds the ratings even if no new results came in.
# Backup xG source: the live Understat downloader (src/data/understat.py).
# Understat has been offline since 2 November 2026. Keep this False until it is back
# online; only then does the pipeline (and `python -m src.data.understat`) download
# new Understat shots. Even then: at most once or twice a day.
UNDERSTAT_DOWNLOAD = False

MODEL_VERSION = 2  # 2: precision-weighted xG calibration (milestone 15b)
