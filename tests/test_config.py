import subprocess

from src import config


def test_start_league_is_bundesliga():
    assert "D1" in config.LEAGUES


def _is_ignored(path: str) -> bool:
    result = subprocess.run(["git", "check-ignore", "-q", path], cwd=config.ROOT)
    return result.returncode == 0


def test_data_and_secrets_are_gitignored_but_code_is_not():
    assert _is_ignored("data/raw/shots.parquet")
    assert _is_ignored(".env")
    assert not _is_ignored("src/data/__init__.py")
