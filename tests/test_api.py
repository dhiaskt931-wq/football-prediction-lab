import json

import pytest
from fastapi.testclient import TestClient

from api import data, settings
from api.main import app

client = TestClient(app)


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok" and body["schema_version"] == settings.SCHEMA_VERSION
    assert "no betting advice" in body["notice"]


def test_forecasts_have_chances_that_add_up():
    r = client.get("/api/forecasts")
    assert r.status_code == 200
    for m in r.json()["matches"]:
        c = m["chances"]
        assert c["home_win"] + c["draw"] + c["away_win"] == pytest.approx(1, abs=1e-3)
        assert len(m["score_grid"]) == 6 and len(m["score_grid"][0]) == 6


def test_teams_and_ratings():
    teams = client.get("/api/teams").json()["teams"]
    assert len(teams) == 18 and "history" not in teams[0]
    first = teams[0]
    r = client.get(f"/api/teams/{first['slug']}/ratings")
    assert r.status_code == 200
    assert r.json()["team"] == first["team"] and len(r.json()["history"]) > 5
    assert {"date", "elo", "attack_pct", "defence_pct"} <= set(r.json()["history"][0])


def test_unknown_team_is_404():
    assert client.get("/api/teams/not-a-team/ratings").status_code == 404


def test_luck_is_sorted_luckiest_first():
    rows = client.get("/api/luck").json()["teams"]
    diffs = [r["points_minus_xpoints"] for r in rows]
    assert diffs == sorted(diffs, reverse=True)


def test_accuracy():
    body = client.get("/api/accuracy").json()
    assert body["season"]["goals"]["all"]["ratio"] > 0
    assert len(body["matches"]) > 0


def test_xg_close_shot_beats_far_shot():
    near = client.post("/api/xg", json={"x": 112, "y": 40}).json()
    far = client.post("/api/xg", json={"x": 90, "y": 40}).json()
    assert near["xg"] > far["xg"] > 0
    assert near["model"] == "simple" and near["reasons"][0]["label"]


def test_xg_breakdown_adds_up():
    # SHAP: start + all pushes = log-odds of the xG
    import math

    r = client.post("/api/xg", json={"x": 108, "y": 35, "body": "Head", "assist": "cross"}).json()
    log_odds = r["start"] + sum(x["push"] for x in r["reasons"])
    assert 1 / (1 + math.exp(-log_odds)) == pytest.approx(r["xg"], abs=1e-4)


def test_xg_penalty_and_bad_input():
    assert client.post("/api/xg", json={"x": 108, "y": 40, "penalty": True}).json()["model"] == "penalty"
    assert client.post("/api/xg", json={"x": 130, "y": 40}).status_code == 422  # off the pitch
    assert client.post("/api/xg", json={"x": 100, "y": 40, "technique": "Rabona"}).status_code == 400
    assert "categories" in client.get("/api/xg/options").json()


def test_missing_export_is_503(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "EXPORT_DIR", tmp_path)
    assert client.get("/api/forecasts").status_code == 503


def test_old_schema_is_refused(tmp_path, monkeypatch):
    (tmp_path / "dashboard" / "D1").mkdir(parents=True)
    (tmp_path / "dashboard" / "D1" / "forecasts.json").write_text(json.dumps({"schema_version": 1}))
    monkeypatch.setattr(settings, "EXPORT_DIR", tmp_path)
    data._read.cache_clear()
    assert client.get("/api/forecasts").status_code == 503


def test_api_needs_only_the_export_folder(tmp_path, monkeypatch):
    """Copy ONLY exports/ somewhere else: every endpoint must still work."""
    import shutil

    shutil.copytree(settings.ROOT / "exports", tmp_path / "exports")
    monkeypatch.setattr(settings, "EXPORT_DIR", tmp_path / "exports")
    for url in ["/health", "/api/forecasts", "/api/teams", "/api/luck", "/api/accuracy", "/api/xg/options"]:
        assert client.get(url).status_code == 200, url
    assert client.post("/api/xg", json={"x": 110, "y": 40}).status_code == 200


def test_api_does_not_import_project_settings():
    import pathlib

    code = "".join(p.read_text(encoding="utf8") for p in pathlib.Path("api").glob("*.py"))
    assert "src.config" not in code and "dotenv" not in code
