"""Grade the forecasts of the current season, matchday by matchday.

Run after build_predictions:  python -m src.pipeline.accuracy
Writes reports/accuracy/<league>_<season>_matchdays.csv, _summary.json and .png
"""

import json

import pandas as pd

from src.config import LEAGUES, PROCESSED_DIR, REPORTS_DIR
from src.data import fixtures
from src.data.football_data import current_season
from src.data.matches import load
from src.models.accuracy import goals_bias, graded_matches, live_forecasts, per_matchday, reconstructed, season_summary
from src.plots import accuracy_chart

FOLDER = REPORTS_DIR / "accuracy"


def grade(league: str, season: int) -> pd.DataFrame:
    matches, _ = load(league)
    schedule = fixtures.parse(fixtures.download(league, season), league, season)
    rebuilt = reconstructed(matches, pd.read_parquet(PROCESSED_DIR / f"predictions_{league}.parquet"),
                            pd.read_parquet(PROCESSED_DIR / f"ratings_{league}.parquet"))  # fmt: skip
    live = live_forecasts(REPORTS_DIR / "forecasts", league, season)
    return graded_matches(matches, schedule, live, rebuilt)


def main() -> None:
    season = current_season()
    FOLDER.mkdir(parents=True, exist_ok=True)
    for league in LEAGUES:
        g = grade(league, season)
        days = per_matchday(g)
        summary = season_summary(g)
        bias = goals_bias(g)
        name = f"{league}_{season}"
        days.to_csv(FOLDER / f"{name}_matchdays.csv")
        (FOLDER / f"{name}_summary.json").write_text(json.dumps({
            "matches": len(g), "kinds": g["kind"].value_counts().to_dict(),
            "benchmark": g["book_source"].value_counts().to_dict(),
            "markets": summary.to_dict("records"), "goals": bias}, indent=2, default=float), encoding="utf8")  # fmt: skip
        accuracy_chart(days, bias, FOLDER / f"{name}.png", title=f"{league} {season}/{(season + 1) % 100:02d}")
        print(f"{league}: {len(g)} matches graded {g['kind'].value_counts().to_dict()}")
        print(summary.round(4).to_string(index=False))
        print(f"goals: predicted {bias['predicted_per_match']:.2f} vs real {bias['real_per_match']:.2f} per match "
              f"(x{bias['ratio']:.2f}, range {bias['ratio_low']:.2f}-{bias['ratio_high']:.2f})")  # fmt: skip


if __name__ == "__main__":
    main()
