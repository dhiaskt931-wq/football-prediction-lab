"""Elo -> expected goals, so Elo can use the same Dixon-Coles score table."""

import numpy as np
import pandas as pd
from sklearn.linear_model import PoissonRegressor


class EloGoals:
    """log(expected goals) = a + b * (home Elo - away Elo) / 100, per side."""

    def fit(self, elo: pd.DataFrame, matches: pd.DataFrame) -> "EloGoals":
        difference = ((elo["home_elo"] - elo["away_elo"]) / 100).to_frame()
        self.home_ = PoissonRegressor(alpha=0).fit(difference, matches["home_goals"])
        self.away_ = PoissonRegressor(alpha=0).fit(difference, matches["away_goals"])
        return self

    def predict(self, elo: pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:
        difference = ((elo["home_elo"] - elo["away_elo"]) / 100).to_frame()
        return self.home_.predict(difference), self.away_.predict(difference)
