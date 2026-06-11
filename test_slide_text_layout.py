"""Tests for dual-caption layout helpers."""

from slide_text_layout import (
    normalize_texts_boxes,
    split_caption_text,
    is_dual_caption,
    default_text_boxes,
)


def test_split_prefers_paragraph_break():
    left, right = split_caption_text("Hello world.\n\nSecond part here.")
    assert left == "Hello world."
    assert right == "Second part here."


def test_split_near_middle():
    left, right = split_caption_text("one two three four five six")
    assert left == "one two three"
    assert right == "four five six"


def test_single_caption_normalizes_to_one_box():
    texts, boxes = normalize_texts_boxes({"text": "Only one caption"})
    assert texts == ["Only one caption", ""]
    assert len(boxes) == 2
    assert not is_dual_caption({"dual_caption": False, "texts": texts}, texts)


def test_dual_caption_preserved():
    data = {
        "dual_caption": True,
        "texts": ["Top line", "Bottom line"],
        "text_boxes": default_text_boxes(),
    }
    texts, boxes = normalize_texts_boxes(data)
    assert texts == ["Top line", "Bottom line"]
    assert len(boxes) == 2
    assert is_dual_caption(data, texts)
