from core.config import DEFAULT_SETTINGS
from core.prompts import build_prompt_from_files


def test_prompt_builder_module_is_available() -> None:
    prompt = build_prompt_from_files(
        str(DEFAULT_SETTINGS.prompt_schema_path),
        str(DEFAULT_SETTINGS.prompt_data_path),
        scene="scene_1",
    )

    assert "Left panel:" in prompt
    assert "Center panel:" in prompt
    assert "Right panel:" in prompt
