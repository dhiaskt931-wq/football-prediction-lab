"""Grade the forecasts of the current season, matchday by matchday.

Run after build_predictions:  python -m src.pipeline.accuracy
Writes reports/accuracy/<league>_<season>_matchdays.csv, _summary.json and .png
"""

import json

import pandas as pd

from src.pipeline.rounding import CSV_FLOAT, rounded
from src.config import LEAGUES, PROCESSED_DIR, REPORTS_DIR, XG_SOURCES
from src.data import fixtures
from src.data.football_data import current_season
from src.data.xg_calibration import pick
from src.models.accuracy import (goals_bias_by_source, graded_matches, live_forecasts, per_matchday,
                                 reconstructed, season_summary)
from src.pipeline.build_ratings import team_xg_for_ratings
from src.plots import accuracy_chart

FOLDER = REPORTS_DIR / "accuracy"


def grade(league: str, season: int) -> pd.DataFrame:
    matches, team_xg, _ = team_xg_for_ratings(league)
    schedule = fixtures.parse(fixtures.download(league, season), league, season)
    rebuilt = reconstructed(matches, pd.read_parquet(PROCESSED_DIR / f"predictions_{league}.parquet"),
                            pd.read_parquet(PROCESSED_DIR / f"ratings_{league}.parquet"))  # fmt: skip
    live = live_forecasts(REPORTS_DIR / "forecasts", league, season)
    g = graded_matches(matches, schedule, live, rebuilt)
    # which xG source the match's own xG comes from (the part of the season)
    home = pick(team_xg, XG_SOURCES).query("is_home")[["season", "team", "opponent", "source"]]
    home = home.rename(columns={"team": "home_team", "opponent": "away_team", "source": "xg_part"})
    return g.merge(home, on=["season", "home_team", "away_team"], how="left", validate="one_to_one")


def main() -> None:
    season = current_season()
    FOLDER.mkdir(parents=True, exist_ok=True)
    for league in LEAGUES:
        g = grade(league, season)
        days = per_matchday(g)
        summary = season_summary(g)
        biases = goals_bias_by_source(g)
        bias = biases["all"]
        name = f"{league}_{season}"
        days.to_csv(FOLDER / f"{name}_matchdays.csv", float_format=CSV_FLOAT)
        keep = ["matchday", "match_date", "home_team", "away_team", "home_goals", "away_goals", "kind", "xg_part",
                "p_home", "p_draw", "p_away", "p_over", "p_btts", "book_home", "book_draw", "book_away", "book_over",
                "predicted_goals"]  # fmt: skip
        g[keep].to_csv(FOLDER / f"{name}_matches.csv", index=False, float_format=CSV_FLOAT)
        (FOLDER / f"{name}_summary.json").write_text(json.dumps(rounded({
            "matches": len(g), "kinds": g["kind"].value_counts().to_dict(),
            "benchmark": g["book_source"].value_counts().to_dict(),
            "markets": summary.to_dict("records"), "goals": biases}), indent=2, default=float), encoding="utf8")  # fmt: skip
        accuracy_chart(days, bias, FOLDER / f"{name}.png", title=f"{league} {season}/{(season + 1) % 100:02d}",
                       fd_bias=biases.get("football_data_scaled"))  # fmt: skip
        print(f"{league}: {len(g)} matches graded {g['kind'].value_counts().to_dict()}")
        print(summary.round(4).to_string(index=False))
        for part, b in biases.items():
            print(f"goals ({part}, {b['matches']} matches): predicted {b['predicted_per_match']:.2f} vs real "
                  f"{b['real_per_match']:.2f} per match (x{b['ratio']:.2f}, range {b['ratio_low']:.2f}-{b['ratio_high']:.2f})")  # fmt: skip


if __name__ == "__main__":
    main()
