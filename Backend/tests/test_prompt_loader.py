"""Unit tests for the Atelier system prompt loader."""

from pathlib import Path

import pytest

from services.prompt_loader import SystemPromptLoader


def test_load_reads_prompt_from_disk(tmp_path: Path) -> None:
    prompt_path = tmp_path / "system_atelier.txt"
    prompt_path.write_text("Atelier persona prompt.", encoding="utf-8")
    loader = SystemPromptLoader(path=prompt_path)

    assert loader.load() == "Atelier persona prompt."


def test_load_caches_prompt_after_first_read(tmp_path: Path) -> None:
    prompt_path = tmp_path / "system_atelier.txt"
    prompt_path.write_text("Initial prompt.", encoding="utf-8")
    loader = SystemPromptLoader(path=prompt_path)

    assert loader.load() == "Initial prompt."

    prompt_path.write_text("Updated prompt.", encoding="utf-8")

    assert loader.load() == "Initial prompt."


def test_load_strips_trailing_whitespace(tmp_path: Path) -> None:
    prompt_path = tmp_path / "system_atelier.txt"
    prompt_path.write_text("Prompt body.\n\n", encoding="utf-8")
    loader = SystemPromptLoader(path=prompt_path)

    assert loader.load() == "Prompt body."


def test_load_raises_when_prompt_file_missing(tmp_path: Path) -> None:
    loader = SystemPromptLoader(path=tmp_path / "missing.txt")

    with pytest.raises(FileNotFoundError):
        loader.load()


def test_default_prompt_path_points_to_repo_asset() -> None:
    loader = SystemPromptLoader()

    assert loader.path.name == "system_atelier.txt"
    assert loader.path.exists()
