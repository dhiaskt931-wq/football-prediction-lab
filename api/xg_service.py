"""The xG calculator: runs the exported Model A (exports/xg_model_a/) through xg()."""

import math

from api import settings
from src.models.xg import DEFAULTS, load_export, xg



def folder():
    return settings.EXPORT_DIR / "xg_model_a"

# plain words for the SHAP breakdown
LABELS = {
    "distance": "Distance to goal",
    "angle": "Angle to goal",
    "body": "Body part",
    "technique": "Technique",
    "situation": "Situation",
    "assist": "Type of pass before the shot",
    "first_time": "First-time shot",
    "under_pressure": "Under pressure",
}


def options() -> dict:
    info, _ = load_export(folder())
    return {"categories": info["categories"], "defaults": DEFAULTS, "penalty_xg": info["penalty_xg"],
            "pitch": {"length": 120, "width": 80, "goal": [120, 40]}, "trained_on": info["trained_on"]}  # fmt: skip


def calculate(shot: dict) -> dict:
    """xG plus the reasons. start + all pushes = log-odds of the xG."""
    result = xg(shot, folder())
    reasons = [r | {"label": LABELS.get(r["feature"], r["feature"])} for r in result["reasons"]]
    start = result["start"]
    return {
        "xg": result["xg"],
        "model": result["model"],
        "start": start,
        "start_xg": None if start is None else 1 / (1 + math.exp(-start)),
        "reasons": reasons,
    }
