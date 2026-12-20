import pytest
import pandas as pd

from src.pipeline import run


def test_rebuild_only_when_something_changed(tmp_path, monkeypatch):
    monkeypatch.setattr(run, "PROCESSED_DIR", tmp_path)
    monkeypatch.setattr(run, "LEAGUES", ["D1"])
    for name in ["ratings", "ratings_end", "predictions"]:
        (tmp_path / f"{name}_D1.parquet").write_text("x")
    prints = {"D1": "abc"}
    assert not run.needs_rebuild({"fingerprints": {"D1": "abc"}}, prints, force=False)
    assert run.needs_rebuild({"fingerprints": {"D1": "old"}}, prints, force=False)
    assert run.needs_rebuild({}, prints, force=False)
    assert run.needs_rebuild({"fingerprints": {"D1": "abc"}}, prints, force=True)
    (tmp_path / "predictions_D1.parquet").unlink()
    assert run.needs_rebuild({"fingerprints": {"D1": "abc"}}, prints, force=False)


def test_lock_blocks_a_second_run(tmp_path, monkeypatch):
    monkeypatch.setattr(run, "LOCK", tmp_path / "pipeline.lock")
    assert run.take_lock()
    assert not run.take_lock()
    (tmp_path / "pipeline.lock").unlink()
    assert run.take_lock()


def test_log_stream_writes_whole_lines():
    lines = []

    class Fake:
        def info(self, text):
            lines.append(text)

    s = run.LogStream(Fake())
    s.write("first ")
    s.write("line\nsecond line\n\n")
    assert lines == ["  first line", "  second line"]


def test_understat_downloader_is_off_by_default(monkeypatch):
    from src import config
    from src.data import understat

    assert config.UNDERSTAT_DOWNLOAD is False
    with pytest.raises(understat.UnderstatDisabled):
        understat.download_all()  # refuses before any request


def test_pipeline_skips_understat_when_off(monkeypatch, tmp_path):
    from src import config
    from src.data import understat

    called = []
    monkeypatch.setattr(understat, "download_all", lambda: called.append("understat"))
    for name in ["build_matches", "build_ratings", "build_predictions", "forecast", "accuracy", "export"]:
        monkeypatch.setattr(getattr(run, name), "main", lambda: None)
    monkeypatch.setattr(run, "fingerprint", lambda league: "same")
    monkeypatch.setattr(run, "health", lambda *args, **kwargs: [])
    monkeypatch.setattr(run, "PROCESSED_DIR", tmp_path)
    monkeypatch.setattr(run, "STATE", tmp_path / "pipeline_state.json")  # never the real state file
    monkeypatch.setattr(run, "LOCK", tmp_path / "pipeline.lock")
    monkeypatch.setattr(run, "setup_logging", lambda: None)

    monkeypatch.setattr(config, "UNDERSTAT_DOWNLOAD", False)
    assert run.run() == 0
    assert called == []
    monkeypatch.setattr(config, "UNDERSTAT_DOWNLOAD", True)
    assert run.run() == 0
    assert called == ["understat"]
