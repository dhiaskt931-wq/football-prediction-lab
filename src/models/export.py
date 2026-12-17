"""Train the final models on ALL men's matches and save them as JSON.

Run:  python -m src.models.export
The exported models also saw the test matches, so never quote a score for them.
The honest scores come from the 80/20 split in milestones 3 and 5.
"""

import json
from pathlib import Path

import pandas as pd

from src.data.statsbomb import load_shots
from src.features.freeze_frame import FREEZE_FRAME_FEATURES
from src.features.shot_context import CONTEXT_CATEGORIES
from src.models.model_a import FEATURES, XGBoostA, prepare_model_a_shots
from src.models.xg import EXPORT_DIR

SIMPLE_FEATURES = [f for f in FEATURES if f not in FREEZE_FRAME_FEATURES]


def export_models(shots: pd.DataFrame, folder: Path = EXPORT_DIR) -> dict:
    """shots: the output of prepare_model_a_shots(). Returns both models."""
    models = {
        "full": XGBoostA().fit(shots),
        "simple": XGBoostA(features=SIMPLE_FEATURES).fit(shots),
    }
    folder.mkdir(parents=True, exist_ok=True)
    columns = {}
    for name, model in models.items():
        encoder, trees = model.model_[0], model.model_[-1]
        columns[name] = list(encoder.get_feature_names_out())
        booster = trees.get_booster()
        booster.feature_names = columns[name]
        booster.save_model(folder / f"{name}.json")
    info = {
        "trained_on": f"{shots['match_id'].nunique()} men's matches (StatsBomb open data)",
        "last_match": str(shots["match_date"].max().date()),
        "penalty_xg": float(models["full"].penalty_xg_),
        "categories": {c: sorted(shots[c].unique()) for c in CONTEXT_CATEGORIES},
        "columns": columns,
    }
    text = json.dumps(info, indent=2, ensure_ascii=False)
    (folder / "info.json").write_text(text, encoding="utf8")
    return models


if __name__ == "__main__":
    export_models(prepare_model_a_shots(load_shots()))
    print(f"Saved to {EXPORT_DIR}")
