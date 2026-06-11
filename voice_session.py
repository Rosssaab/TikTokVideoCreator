"""Per-group audio folders inside a draft bundle."""

from __future__ import annotations

import os

AUDIO_PREFIX = "audio_group_"


def is_slide_audio_file(name: str) -> bool:
    lower = name.lower()
    return name.startswith(AUDIO_PREFIX) and lower.endswith((".wav", ".mp3", ".m4a", ".aac"))


def ensure_dir(path: str) -> str:
    os.makedirs(path, exist_ok=True)
    return path


def group_voice_dir(parent_audio_dir: str, group_index: int) -> str:
    """WAV storage folder — flat under bundle/audio/ (group index is in filenames)."""
    _ = group_index
    return ensure_dir(os.path.abspath(parent_audio_dir))
