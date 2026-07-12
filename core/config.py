from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class AccountConfig:
    name: str
    user_data_dir: Path
    port: int


@dataclass(frozen=True)
class Settings:
    root_dir: Path
    output_dir: Path
    crops_dir: Path
    videos_dir: Path
    profiles_dir: Path
    chrome_profile_dir: Path
    prompt_schema_path: Path
    prompt_data_path: Path
    video_prompt_data_path: Path
    accounts: dict[str, AccountConfig] = field(default_factory=dict)

    @classmethod
    def default(cls, root_dir: str | os.PathLike[str] | None = None) -> "Settings":
        root = Path(root_dir or Path(__file__).resolve().parent.parent).resolve()
        profiles_dir = root / "profiles"
        accounts = {
            "akun1": AccountConfig("akun1", profiles_dir / "akun1", 9222),
            "akun2": AccountConfig("akun2", profiles_dir / "akun2", 9223),
            "akun3": AccountConfig("akun3", profiles_dir / "akun3", 9224),
        }
        return cls(
            root_dir=root,
            output_dir=(root / "output").resolve(),
            crops_dir=(root / "artifacts" / "crops").resolve(),
            videos_dir=(root / "output" / "videos").resolve(),
            profiles_dir=profiles_dir.resolve(),
            chrome_profile_dir=(root / "chrome_profile").resolve(),
            prompt_schema_path=(root / "prompt.txt").resolve(),
            prompt_data_path=(root / "prompt_data.json").resolve(),
            video_prompt_data_path=(root / "vidio" / "prompt_data.json").resolve(),
            accounts=accounts,
        )


DEFAULT_SETTINGS = Settings.default()


def ensure_dir(path: str | os.PathLike[str]) -> Path:
    path = Path(path)
    path.mkdir(parents=True, exist_ok=True)
    return path


def build_output_path(base_dir: str | os.PathLike[str], account: str, scene: str, kind: str, suffix: str) -> Path:
    """Bangun path hasil output yang terorganisir per akun, scene, dan jenis artefak."""
    root = ensure_dir(base_dir)
    target_dir = root / account / scene / kind
    ensure_dir(target_dir)
    return target_dir / f"{scene}_{suffix}"


def load_json(path: str | os.PathLike[str]) -> dict[str, Any]:
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def resolve_path(path: str | os.PathLike[str]) -> Path:
    return Path(path).expanduser().resolve() if str(path).startswith("~") else Path(path).resolve()


def load_settings_from_file(path: str | os.PathLike[str]) -> Settings:
    config_path = resolve_path(path)
    with open(config_path, "r", encoding="utf-8") as fh:
        raw_config = json.load(fh)

    root_dir = resolve_path(raw_config.get("root_dir", DEFAULT_SETTINGS.root_dir))
    accounts_config = raw_config.get("accounts", {})
    accounts = {
        name: AccountConfig(
            name=name,
            user_data_dir=resolve_path(account.get("user_data_dir", DEFAULT_SETTINGS.accounts[name].user_data_dir)),
            port=int(account.get("port", DEFAULT_SETTINGS.accounts[name].port)),
        )
        for name, account in accounts_config.items()
    }

    return Settings(
        root_dir=root_dir,
        output_dir=resolve_path(raw_config.get("output_dir", root_dir / "output")),
        crops_dir=resolve_path(raw_config.get("crops_dir", root_dir / "crops")),
        videos_dir=resolve_path(raw_config.get("videos_dir", root_dir / "videos")),
        profiles_dir=resolve_path(raw_config.get("profiles_dir", root_dir / "profiles")),
        chrome_profile_dir=resolve_path(raw_config.get("chrome_profile_dir", root_dir / "chrome_profile")),
        prompt_schema_path=resolve_path(raw_config.get("prompt_schema_path", root_dir / "prompt.txt")),
        prompt_data_path=resolve_path(raw_config.get("prompt_data_path", root_dir / "prompt_data.json")),
        video_prompt_data_path=resolve_path(raw_config.get("video_prompt_data_path", root_dir / "vidio" / "prompt_data.json")),
        accounts=accounts,
    )
