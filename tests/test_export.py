import json

import numpy as np
import pandas as pd
import pytest

from src.pipeline import export


def test_clean_makes_plain_json():
    value = {"a": np.float64(0.123456), "b": np.nan, "c": pd.Timestamp("2026-12-13"),
             "d": [np.int64(3), np.bool_(True)], 5: "x"}  # fmt: skip
    out = export.clean(value)
    assert out == {"a": 0.1235, "b": None, "c": "2026-12-13", "d": [3, True], "5": "x"}
    json.dumps(out, allow_nan=False)  # must not fail


def test_write_refuses_invalid_json(tmp_path):
    with pytest.raises(TypeError):
        export.write(tmp_path / "x.json", {"bad": object()})


def test_every_file_carries_the_notice():
    head = export.header("D1", 2026, pd.Timestamp("2026-12-13"))
    assert "no betting advice" in head["notice"]
    assert head["season"] == "2026/27" and head["schema_version"] == export.SCHEMA_VERSION


def test_forecasts_file_reads_the_newest_matchday(tmp_path, monkeypatch):
    folder = tmp_path / "forecasts"
    folder.mkdir()
    row = {"matchday": 15, "made_on": "2027-01-05", "home_team": "A", "away_team": "B", "planned_date": "2027-01-09",
           "home_xg": 1.5, "away_xg": 1.0, "p_home": 0.5, "p_draw": 0.25, "p_away": 0.25, "p_over_2_5": 0.6,
           "p_under_2_5": 0.4, "p_btts": 0.5, "likely_scores": [["1-0", 0.1]], "why": ["A have the best attack."]}  # fmt: skip
    (folder / "D1_2026_md14.json").write_text(json.dumps([row | {"matchday": 14}]), encoding="utf8")
    (folder / "D1_2026_md15.json").write_text(json.dumps([row]), encoding="utf8")
    monkeypatch.setattr(export, "REPORTS_DIR", tmp_path)
    f = export.forecasts_file("D1", 2026)
    assert f["matchday"] == 15
    m = f["matches"][0]
    assert m["chances"]["home_win"] == 0.5 and m["likely_scores"] == [{"score": "1-0", "chance": 0.1}]


def test_slugs_are_url_safe():
    assert export.slug("M'gladbach") == "mgladbach"
    assert export.slug("Bayern Munich") == "bayern-munich"
    assert export.slug("1. FC Köln") == "1-fc-koln"
