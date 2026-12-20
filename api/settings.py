"""Settings from environment variables, with defaults for running on your own PC.

FPL_EXPORT_DIR   folder with dashboard/ and xg_model_a/ (default: the repo's exports/)
FPL_LEAGUE       league folder to serve (default: D1)
FPL_CORS_ORIGINS comma-separated web addresses allowed to call the API from a browser,
                 e.g. https://football-prediction-lab.vercel.app (default: the Vite dev server)
"""

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXPORT_DIR = Path(os.environ.get("FPL_EXPORT_DIR", ROOT / "exports"))
LEAGUE = os.environ.get("FPL_LEAGUE", "D1")
CORS_ORIGINS = [o.strip() for o in os.environ.get("FPL_CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",") if o.strip()]
SCHEMA_VERSION = 2  # the export schema this API understands
