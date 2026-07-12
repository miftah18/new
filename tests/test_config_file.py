from pathlib import Path

from core.config import load_settings_from_file


def test_load_settings_from_file(tmp_path: Path):
    config_path = tmp_path / "settings.json"
    config_path.write_text(
        '{"root_dir": "D:/project/gemini", "accounts": {"akun1": {"port": 9225}}}',
        encoding="utf-8",
    )

    settings = load_settings_from_file(config_path)

    assert settings.root_dir == Path("D:/project/gemini").resolve()
    assert settings.accounts["akun1"].port == 9225
