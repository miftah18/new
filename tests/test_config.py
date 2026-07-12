from pathlib import Path

from core.config import Settings


def test_settings_default_paths_are_resolved():
    settings = Settings.default(root_dir=Path("D:/project/gemini"))

    assert settings.root_dir == Path("D:/project/gemini").resolve()
    assert settings.output_dir == (Path("D:/project/gemini") / "output").resolve()
    assert settings.crops_dir == (Path("D:/project/gemini") / "artifacts" / "crops").resolve()
    assert settings.videos_dir == (Path("D:/project/gemini") / "output" / "videos").resolve()
    assert settings.accounts["akun1"].port == 9222
