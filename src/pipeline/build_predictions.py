"""Match probabilities (Poisson and Dixon-Coles) for every match with ratings.

Run after build_ratings:  python -m src.pipeline.build_predictions
"""

import pandas as pd

from src.config import LEAGUES, PROCESSED_DIR
from src.models.match_model import SETTINGS, predict


def main() -> None:
    for league in LEAGUES:
        ratings = pd.read_parquet(PROCESSED_DIR / f"ratings_{league}.parquet")
        known = ratings[ratings["pred_home_xg"].notna()]
        keys = known[["league", "season", "match_date", "home_team", "away_team"]]
        parts = [keys]
        for model, s in SETTINGS.items():
            home = s["scale"] * known["pred_home_xg"]
            away = s["scale"] * known["pred_away_xg"]
            parts.append(predict(home, away, s["rho"]).add_prefix(f"{model}_"))
        table = pd.concat(parts, axis=1)
        table.to_parquet(PROCESSED_DIR / f"predictions_{league}.parquet", index=False)
        print(f"{league}: predictions for {len(table)} matches")


if __name__ == "__main__":
    main()
