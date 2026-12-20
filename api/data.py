"""Read the exported JSON files. Nothing else: never data/ or .env."""

import json
from functools import lru_cache
from pathlib import Path

from api import settings


class ExportMissing(Exception):
    """The export file is not there (pipeline not run yet?)."""


@lru_cache(maxsize=16)
def _read(path: Path, modified: float) -> dict:
    # modified is part of the cache key: a new file is read again
    return json.loads(path.read_text(encoding="utf8"))


def load(name: str, league: str | None = None) -> dict:
    path = settings.EXPORT_DIR / "dashboard" / (league or settings.LEAGUE) / f"{name}.json"
    if not path.exists():
        raise ExportMissing(f"{path.name} not found. Run: python -m src.pipeline.run")
    data = _read(path, path.stat().st_mtime)
    if data.get("schema_version") != settings.SCHEMA_VERSION:
        raise ExportMissing(f"{path.name} has schema {data.get('schema_version')}, the API expects {settings.SCHEMA_VERSION}")
    return data


def header(data: dict) -> dict:
    keys = ["schema_version", "model_version", "notice", "league", "season", "data_until", "generated_on"]
    return {k: data[k] for k in keys}
