"""Up to two caption text boxes per slide, positioned independently in preview."""

from __future__ import annotations

import re

NUM_TEXT_BOXES = 2
PREVIEW_REF_W = 400

# YouTube landscape export: square image on the left, text panel on the right.
LANDSCAPE_IMAGE_X_FRAC = 9 / 16


def is_landscape_format(format_name: str | None) -> bool:
    name = (format_name or "").lower()
    return "landscape" in name or "16:9" in name


def is_portrait_format(format_name: str | None) -> bool:
    name = (format_name or "").lower()
    return "portrait" in name or "9:16" in name or not is_landscape_format(format_name)


def default_text_box(format_name: str | None = None) -> dict:
    return default_text_boxes_for_format(format_name)[0]


def default_text_boxes() -> list[dict]:
    return default_text_boxes_for_format(None)


def default_text_boxes_for_format(format_name: str | None = None) -> list[dict]:
    """Caption box defaults — portrait stacks text below image; landscape uses right panel."""
    if is_landscape_format(format_name):
        left = LANDSCAPE_IMAGE_X_FRAC
        pad = 0.03
        width = max(0.2, 1.0 - left - pad * 2)
        return [
            {"x": left + pad, "y": 0.06, "w": width, "h": 0.40},
            {"x": left + pad, "y": 0.52, "w": width, "h": 0.40},
        ]
    return [
        {"x": 0.05, "y": 0.05, "w": 0.9, "h": 0.28},
        {"x": 0.05, "y": 0.68, "w": 0.9, "h": 0.28},
    ]


def split_caption_text(text: str) -> tuple[str, str]:
    """Split caption into two parts near the middle, preferring natural breaks."""
    text = (text or "").strip()
    if not text:
        return "", ""

    for sep in ("\n\n", "\n"):
        if sep in text:
            left, right = text.split(sep, 1)
            left, right = left.strip(), right.strip()
            if left and right:
                return left, right

    for sep in (". ", "! ", "? ", "; ", ", "):
        idx = text.find(sep)
        if idx > 0:
            split_at = idx + len(sep.rstrip())
            left, right = text[:split_at].strip(), text[split_at:].strip()
            if len(left.split()) >= 2 and right:
                return left, right

    words = text.split()
    if len(words) < 2:
        return text, ""
    mid = len(words) // 2
    return " ".join(words[:mid]), " ".join(words[mid:])


def is_dual_caption(data: dict, texts: list[str] | None = None) -> bool:
    if data.get("dual_caption"):
        return True
    source = texts if texts is not None else data.get("texts") or []
    if len(source) > 1 and str(source[1]).strip():
        return True
    if (data.get("text2") or "").strip():
        return True
    return False


def normalize_texts_boxes(
    data: dict,
    defaults: list[dict] | None = None,
) -> tuple[list[str], list[dict]]:
    """Return up to two caption strings and matching text boxes."""
    defaults = defaults or default_text_boxes()

    texts = data.get("texts")
    if texts is None:
        t1 = (data.get("text") or "").strip()
        t2 = (data.get("text2") or "").strip()
        texts = [t1, t2]
    else:
        texts = [str(t) for t in list(texts)]

    while len(texts) < NUM_TEXT_BOXES:
        texts.append("")
    texts = texts[:NUM_TEXT_BOXES]

    boxes = data.get("text_boxes")
    if boxes:
        boxes = [dict(b) for b in list(boxes)]
    elif data.get("text_box"):
        boxes = [dict(data["text_box"])]
    elif data.get("text_box2"):
        boxes = [dict(data.get("text_box", defaults[0])), dict(data["text_box2"])]
    else:
        boxes = []

    while len(boxes) < NUM_TEXT_BOXES:
        boxes.append(dict(defaults[len(boxes)]))
    boxes = boxes[:NUM_TEXT_BOXES]

    dual = is_dual_caption(data, texts)
    if not dual:
        merged = " ".join(t.strip() for t in texts if t and str(t).strip())
        texts = [merged, ""]
        boxes = [boxes[0], dict(defaults[1])]

    return texts, boxes
