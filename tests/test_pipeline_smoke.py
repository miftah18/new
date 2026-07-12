from pathlib import Path

from core.config import DEFAULT_SETTINGS


def test_root_dir_exists():
    assert Path(DEFAULT_SETTINGS.root_dir).exists()


def test_requirements_file_exists():
    assert (Path(DEFAULT_SETTINGS.root_dir) / "requirements.txt").exists()
