import pandas as pd
import pytest

from src.data.xg_calibration import add_scaled, pair, pick, scale_factor


def rows(source, days, xg):
    out = []
    for i, (day, value) in enumerate(zip(days, xg)):
        for team, opp, home in [("A", "B", True), ("B", "A", False)]:
            out.append({"source": source, "source_match_id": f"{source}{i}", "league": "D1",
                        "season": 2026, "match_date": pd.Timestamp(day), "team": team + str(i),
                        "opponent": opp + str(i), "is_home": home, "goals": 1, "xg": value})  # fmt: skip
    return pd.DataFrame(out)


def table():
    old = rows("old", ["2026-08-28", "2026-09-05"], [2.0, 1.0])
    new = rows("new", ["2026-08-28", "2026-09-05", "2026-10-01"], [1.6, 0.8, 1.0])
    return pd.concat([old, new], ignore_index=True)


def test_factor_makes_the_new_level_equal_the_old():
    pairs = pair(table(), "old", "new")
    assert len(pairs) == 4
    assert scale_factor(pairs) == pytest.approx(3.0 / 2.4)


def test_scaled_rows_only_after_the_shared_matches():
    t, info = add_scaled(table(), "old", "new")
    scaled = t[t["source"] == "new_scaled"]
    assert len(scaled) == 2 and (scaled["match_date"] == pd.Timestamp("2026-10-01")).all()
    assert scaled["xg"].iloc[0] == pytest.approx(1.0 * 3.0 / 2.4)
    assert info["shared_matches"] == 2


def test_pick_takes_the_first_source_and_keeps_its_name():
    t, _ = add_scaled(table(), "old", "new")
    chosen = pick(t, ["old", "new_scaled"])
    assert len(chosen) == 6
    assert chosen["source"].value_counts().to_dict() == {"old": 4, "new_scaled": 2}


def test_a_match_on_the_last_shared_day_missing_in_the_old_source_is_added():
    t = table()
    extra = rows("new", ["2026-09-05"], [2.0]).assign(source_match_id="extra", team=["X", "Y"], opponent=["Y", "X"])
    t, _ = add_scaled(pd.concat([t, extra], ignore_index=True), "old", "new")
    scaled = t[t["source"] == "new_scaled"]
    assert set(scaled["team"]) == {"X", "Y", "A2", "B2"}
