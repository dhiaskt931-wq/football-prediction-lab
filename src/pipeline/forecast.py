"""Forecasts for the next Bundesliga matchday. No betting advice.

Run after build_ratings:  python -m src.pipeline.forecast
Writes reports/forecasts/<league>_<season>_md<NN>.csv, .json and .png
"""

import json
from datetime import date

import pandas as pd

from src.pipeline.rounding import CSV_FLOAT
from src.config import LEAGUES, PROCESSED_DIR, REPORTS_DIR, XG_SOURCES
from src.data import fixtures
from src.data.football_data import current_season
from src.models.forecast import forecast
from src.models.xg_ratings import ratings_on
from src.pipeline.build_ratings import team_xg_for_ratings
from src.plots import forecast_cards

FOLDER = REPORTS_DIR / "forecasts"


def make(league: str, season: int) -> pd.DataFrame:
    matches, team_xg, info = team_xg_for_ratings(league)
    end = pd.read_parquet(PROCESSED_DIR / f"ratings_end_{league}.parquet")
    schedule = fixtures.parse(fixtures.download(league, season), league, season)
    coming = fixtures.next_matchday(schedule, matches[matches["season"] == season])
    if coming.empty:
        return coming
    data_until = matches.loc[matches["season"] == season, "match_date"].max()
    teams = sorted(set(schedule["home_team"]) | set(schedule["away_team"]))
    day = max(coming["planned_date"].min(), data_until + pd.Timedelta(days=1))
    ratings, base, bonus = ratings_on(matches, team_xg, day, end, source=XG_SOURCES)
    # for the "why": how the ratings changed over the last 4 weeks of matches
    latest, _, _ = ratings_on(matches, team_xg, data_until + pd.Timedelta(days=1), end, source=XG_SOURCES)
    earlier, _, _ = ratings_on(matches, team_xg, data_until - pd.Timedelta(days=27), end, source=XG_SOURCES)
    # Only differences between teams are fixed, so compare each fit with its league average
    relative = lambda r: r.reindex(teams) - r.reindex(teams).mean()  # noqa: E731
    change = relative(latest) - relative(earlier)
    table = forecast(coming, ratings.loc[teams], base, bonus, change=change)
    return table.assign(
        data_until=data_until.date().isoformat(),
        made_on=date.today().isoformat(),
        xg_sources=" + ".join(XG_SOURCES) + f" (football-data x {info['factor']:.3f})",
    )


def save(table: pd.DataFrame) -> str:
    FOLDER.mkdir(parents=True, exist_ok=True)
    first = table.iloc[0]
    name = f"{first['league']}_{first['season']}_md{first['matchday']:02d}"
    out = table.assign(planned_date=table["planned_date"].dt.date.astype(str))
    out.drop(columns=["likely_scores", "why", "score_grid"]).assign(
        likely_scores=[" / ".join(f"{s} ({p:.0%})" for s, p in x) for x in table["likely_scores"]],
        why=[" ".join(w) for w in table["why"]],
    ).to_csv(FOLDER / f"{name}.csv", index=False, float_format=CSV_FLOAT)
    records = json.loads(out.to_json(orient="records", double_precision=4))
    path = FOLDER / f"{name}.json"
    if path.exists():
        # Part of the matchday may already be played: keep the earlier forecasts
        # of matches that are not in this run, so the tracker can grade them.
        new = {(r["home_team"], r["away_team"]) for r in records}
        old = json.loads(path.read_text(encoding="utf8"))
        records = [r for r in old if (r["home_team"], r["away_team"]) not in new] + records
    path.write_text(json.dumps(records, indent=2, ensure_ascii=False), encoding="utf8")
    forecast_cards(table, FOLDER / f"{name}.png")
    return name


def main() -> None:
    season = current_season()
    for league in LEAGUES:
        table = make(league, season)
        if table.empty:
            print(f"{league}: no matches left this season")
            continue
        name = save(table)
        print(f"{league}: forecasts for matchday {table['matchday'].iloc[0]} -> reports/forecasts/{name}.*")
        for _, r in table.iterrows():
            print(f"  {r.home_team:>14} {r.home_xg:.1f}-{r.away_xg:.1f} {r.away_team:<14} "
                  f"H {r.p_home:.0%} D {r.p_draw:.0%} A {r.p_away:.0%}  O2.5 {r.p_over_2_5:.0%}  BTTS {r.p_btts:.0%}")  # fmt: skip


if __name__ == "__main__":
    main()
