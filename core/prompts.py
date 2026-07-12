from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any


class SchemaValidationError(Exception):
    """Raised when prompt data does not conform to the schema."""


def load_schema(schema_path: str | Path) -> dict[str, Any]:
    with open(schema_path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def load_data(data_path: str | Path) -> dict[str, Any]:
    with open(data_path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def validate_data(schema: dict[str, Any], data: dict[str, Any]) -> bool:
    """Validate prompt data against the schema with lightweight checks."""
    errors: list[str] = []

    anchor_schema = schema["properties"]["anchor"]["properties"]
    anchor_data = data.get("anchor", {})

    for key, spec in anchor_schema.items():
        if key not in anchor_data:
            errors.append(f"anchor.{key} hilang di data")
        elif "const" in spec and anchor_data[key] != spec["const"]:
            errors.append(
                f"anchor.{key} tidak sama dengan schema (anchor terkunci, tidak boleh diubah)"
            )

    video_defaults_schema = schema["properties"]["video_defaults"]["properties"]
    video_defaults_data = data.get("video_defaults", {})

    for key, spec in video_defaults_schema.items():
        if key not in video_defaults_data:
            errors.append(f"video_defaults.{key} hilang di data")
        elif "const" in spec and video_defaults_data[key] != spec["const"]:
            errors.append(
                f"video_defaults.{key} tidak sama dengan schema (terkunci, tidak boleh diubah)"
            )

    scene_pattern = re.compile(r"^scene_[0-9]+$")
    panel_def = schema["definitions"]["panel"]["properties"]
    scenes_data = data.get("scenes", {})

    if not scenes_data:
        errors.append("scenes kosong, minimal harus ada satu scene (mis. scene_1)")

    for scene_name, scene in scenes_data.items():
        if not scene_pattern.match(scene_name):
            errors.append(f"nama scene '{scene_name}' tidak sesuai pola scene_<angka>")
            continue

        panels_data = scene.get("panels", {})
        for panel_name in ("left", "center", "right"):
            panel = panels_data.get(panel_name)
            if panel is None:
                errors.append(f"scenes.{scene_name}.panels.{panel_name} hilang di data")
                continue
            for field, spec in panel_def.items():
                value = panel.get(field)
                if value is None:
                    errors.append(f"scenes.{scene_name}.panels.{panel_name}.{field} hilang di data")
                elif "minLength" in spec and len(value) < spec["minLength"]:
                    errors.append(
                        f"scenes.{scene_name}.panels.{panel_name}.{field} terlalu pendek "
                        f"(min {spec['minLength']} karakter)"
                    )

    if "global_rules" not in data:
        errors.append("global_rules hilang di data")

    if errors:
        raise SchemaValidationError("Data tidak valid terhadap schema:\n- " + "\n- ".join(errors))

    return True


def build_video_prompt(data: dict[str, Any], scene: str, panel_name: str) -> str:
    scenes = data.get("scenes", {})
    if scene not in scenes:
        available = ", ".join(sorted(scenes.keys())) or "(tidak ada)"
        raise KeyError(f"Scene '{scene}' tidak ditemukan. Scene tersedia: {available}")

    panels = scenes[scene]["panels"]
    if panel_name not in panels:
        raise KeyError(f"Panel '{panel_name}' tidak ditemukan di {scene}. Pilih: left, center, right")

    return panels[panel_name]["motion_prompt"]


def build_prompt_text(data: dict[str, Any], scene: str) -> str:
    anchor = data["anchor"]
    global_rules = data["global_rules"]

    scenes = data.get("scenes", {})
    if scene not in scenes:
        available = ", ".join(sorted(scenes.keys())) or "(tidak ada)"
        raise KeyError(f"Scene '{scene}' tidak ditemukan di prompt_data.json. Scene tersedia: {available}")

    panels = scenes[scene]["panels"]

    def panel_block(name: str, panel: dict[str, Any]) -> str:
        positive = (
            f"{anchor['character']}, "
            f"{panel['angle']}, "
            f"{panel['expression']}, "
            f"{panel['action']}, "
            f"{anchor['outfit']}, "
            f"{anchor['environment']}, "
            f"{anchor['lighting']}, "
            f"{anchor['framing']}, "
            f"{anchor['quality_tags']}"
        )
        negative = anchor["negative"]
        return f"{name} panel: [Positive:\n{positive}\nNegative:\n{negative}]"

    lines = [
        "This is a triptych frame with three independent vertical panels.",
        "Each panel animates independently and does not affect the others.",
        "The same woman, same outfit, same environment, and same lighting must appear "
        "identically in all three panels — only her hand action changes.",
        "",
        panel_block("Left", panels["left"]),
        "",
        panel_block("Center", panels["center"]),
        "",
        panel_block("Right", panels["right"]),
        "",
        global_rules,
    ]

    return "\n".join(lines)


def build_prompt_from_files(schema_path: str | Path, data_path: str | Path, scene: str = "scene_1") -> str:
    schema = load_schema(schema_path)
    data = load_data(data_path)
    validate_data(schema, data)
    return build_prompt_text(data, scene)


def list_scenes(data_path: str | Path) -> list[str]:
    data = load_data(data_path)
    scenes = list(data.get("scenes", {}).keys())
    return sorted(scenes, key=lambda s: int(s.split("_")[1]))
