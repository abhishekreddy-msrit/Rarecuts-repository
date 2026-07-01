"""Cached loader for the Atelier system prompt asset."""

from pathlib import Path

DEFAULT_PROMPT_PATH = Path(__file__).resolve().parent.parent / "prompts" / "system_atelier.txt"


class SystemPromptLoader:
    """Load and cache the system prompt from disk."""

    def __init__(self, path: Path | None = None) -> None:
        self._path = path or DEFAULT_PROMPT_PATH
        self._cached_prompt: str | None = None

    @property
    def path(self) -> Path:
        return self._path

    def load(self) -> str:
        if self._cached_prompt is None:
            self._cached_prompt = self._path.read_text(encoding="utf-8").strip()
        return self._cached_prompt
