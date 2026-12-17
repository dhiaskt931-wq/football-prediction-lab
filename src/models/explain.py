"""SHAP: how much did each feature push a shot's xG up or down?"""

import pandas as pd
import shap


def original_feature(column: str, features: list[str]) -> str:
    """"assist_through ball" belongs to the feature "assist"."""
    if column in features:
        return column
    return next(f for f in features if column.startswith(f + "_"))


def shap_pushes(model, shots: pd.DataFrame) -> tuple[pd.DataFrame, float]:
    """One row per shot, one column per feature, on the log-odds scale.

    The start value + all pushes of a shot = the model's output for that shot.
    Categories were split into 0/1 columns, here we add them up again.
    """
    columns, trees = model.model_[0], model.model_[-1]
    table = columns.transform(shots[model.features])
    explainer = shap.TreeExplainer(trees)
    values = pd.DataFrame(
        explainer.shap_values(table), columns=columns.get_feature_names_out()
    )
    owner = [original_feature(c, model.features) for c in values.columns]
    pushes = values.T.groupby(owner).sum().T[model.features]
    pushes.index = shots.index
    return pushes, float(explainer.expected_value)
