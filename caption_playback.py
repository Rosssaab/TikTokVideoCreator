"""Map voice word timings onto edited caption text for preview highlighting."""

from __future__ import annotations

from difflib import SequenceMatcher


def _split_words(text: str) -> list[str]:
    return (text or "").split()


def _original_word_index_at_time(time_sec: float, word_timings: list) -> int:
    if not word_timings:
        return -1
    for i, word in enumerate(word_timings):
        start = float(word.get("start", 0))
        end = start + float(word.get("duration", 0))
        if start <= time_sec < end:
            return i
    if time_sec >= float(word_timings[-1].get("start", 0)):
        return len(word_timings) - 1
    return 0


def map_original_word_index_to_display(
    original_words: list[str],
    display_words: list[str],
    original_index: int,
) -> int:
    """Best-guess map from a transcribed word index to an edited caption index."""
    if not display_words:
        return -1
    if not original_words:
        return min(len(display_words) - 1, max(0, original_index))
    if original_index < 0:
        return 0
    if original_index >= len(original_words):
        return len(display_words) - 1

    matcher = SequenceMatcher(None, original_words, display_words)
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal" and i1 <= original_index < i2:
            return j1 + (original_index - i1)
        if tag == "replace" and i1 <= original_index < i2:
            old_span = max(1, i2 - i1)
            new_span = max(1, j2 - j1)
            rel = (original_index - i1) / old_span
            return j1 + min(new_span - 1, int(rel * new_span))
        if tag == "delete" and i1 <= original_index < i2:
            return min(j1, len(display_words) - 1)

    return min(len(display_words) - 1, max(0, original_index))


def dual_caption_state_at_time(
    time_sec: float,
    duration: float,
    texts: list[str],
    word_timings: list,
    original_text: str,
) -> list[tuple[bool, int]]:
    """
    Per caption box: (visible, highlight_word_index).

    Dual captions play in order — box 1 is shown and highlighted first, then box 2
    appears while box 1 stays on screen. highlight_word_index -1 means plain text.
    """
    cleaned = [str(t or "").strip() for t in (texts or [])]
    while len(cleaned) < 2:
        cleaned.append("")
    counts = [len(t.split()) if t else 0 for t in cleaned]
    n0, n1 = counts[0], counts[1]

    if n0 == 0 and n1 == 0:
        return [(False, -1), (False, -1)]

    if n1 == 0:
        combined = cleaned[0]
        global_idx = highlight_index_at_time(
            time_sec, duration, word_timings, original_text or combined, combined
        )
        return [(bool(n0), global_idx if n0 else -1), (False, -1)]

    combined = f"{cleaned[0]} {cleaned[1]}".strip()
    orig = (original_text or "").strip() or combined
    global_idx = highlight_index_at_time(
        time_sec, duration, word_timings, orig, combined
    )

    if global_idx < 0:
        return [(True, -1), (False, -1)]
    if global_idx < n0:
        return [(True, global_idx), (False, -1)]
    if global_idx < n0 + n1:
        return [(True, -1), (True, global_idx - n0)]
    return [(True, -1), (True, -1)]


def highlight_index_at_time(
    time_sec: float,
    duration: float,
    word_timings: list,
    original_text: str,
    display_text: str,
) -> int:
    """Return which display caption word should be highlighted at *time_sec*."""
    display_words = _split_words(display_text)
    if not display_words:
        return -1

    original_words = _split_words(original_text)
    if word_timings and original_text.strip() and original_text.strip() != display_text.strip():
        orig_idx = _original_word_index_at_time(time_sec, word_timings)
        return map_original_word_index_to_display(original_words, display_words, orig_idx)

    if duration > 0:
        progress = min(1.0, max(0.0, time_sec / duration))
        return min(len(display_words) - 1, int(len(display_words) * progress))
    return -1
