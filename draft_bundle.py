"""Self-contained draft folders: draft.json + images/ + audio/."""

from __future__ import annotations

import json
import os
import shutil

DRAFT_JSON_NAME = "draft.json"
DRAFT_FORMAT_VERSION = 2
IMAGES_SUBDIR = "images"
AUDIO_SUBDIR = "audio"
OUTPUT_VIDEO_SUBDIR = "OutputVideo"


def bundle_root_from_json(draft_json_path: str) -> str:
    """Return the folder that owns this draft's assets."""
    draft_json_path = os.path.abspath(draft_json_path)
    parent = os.path.dirname(draft_json_path)
    if os.path.basename(draft_json_path).lower() == DRAFT_JSON_NAME:
        return parent
    stem = os.path.splitext(os.path.basename(draft_json_path))[0]
    nested = os.path.join(parent, stem)
    if os.path.isdir(nested):
        return nested
    return parent


def prepare_draft_save_path(user_selected_path: str) -> tuple[str, str]:
    """
    Map a save-dialog path to (bundle_dir, json_path).

    ``drafts/MyDraft.json`` -> ``drafts/MyDraft/draft.json``
    """
    user_selected_path = os.path.abspath(user_selected_path)
    parent = os.path.dirname(user_selected_path)
    basename = os.path.basename(user_selected_path)
    stem, ext = os.path.splitext(basename)
    if basename.lower() == DRAFT_JSON_NAME:
        return parent, user_selected_path
    bundle_dir = os.path.join(parent, stem)
    json_path = os.path.join(bundle_dir, DRAFT_JSON_NAME)
    return bundle_dir, json_path


def bundle_images_dir(bundle_dir: str) -> str:
    return os.path.join(os.path.abspath(bundle_dir), IMAGES_SUBDIR)


def bundle_audio_dir(bundle_dir: str) -> str:
    return os.path.join(os.path.abspath(bundle_dir), AUDIO_SUBDIR)


def bundle_output_video_dir(bundle_dir: str, *, create: bool = True) -> str:
    """Default export folder for a draft: ``<draft>/OutputVideo``."""
    path = os.path.join(os.path.abspath(bundle_dir), OUTPUT_VIDEO_SUBDIR)
    if create:
        _ensure_dir(path)
    return path


def ensure_bundle_structure(bundle_dir: str) -> str:
    """Create images/ and audio/ under a draft bundle."""
    bundle_dir = os.path.abspath(bundle_dir)
    _ensure_dir(bundle_images_dir(bundle_dir))
    _ensure_dir(bundle_audio_dir(bundle_dir))
    return bundle_dir


def draft_json_has_saved_groups(json_path: str) -> bool:
    """True when draft.json on disk already contains at least one saved group."""
    if not json_path or not os.path.isfile(json_path):
        return False
    try:
        with open(json_path, encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, json.JSONDecodeError):
        return False
    if isinstance(data, dict):
        groups = data.get("groups", [])
    else:
        groups = data
    return bool(groups)


def copy_bundle_contents(src_bundle_dir: str, dst_bundle_dir: str) -> None:
    """Copy images/ and audio/ from one draft bundle folder to another."""
    src_bundle_dir = os.path.abspath(src_bundle_dir)
    dst_bundle_dir = ensure_bundle_structure(dst_bundle_dir)
    if src_bundle_dir == dst_bundle_dir:
        return
    for subdir in (IMAGES_SUBDIR, AUDIO_SUBDIR):
        src_sub = os.path.join(src_bundle_dir, subdir)
        if not os.path.isdir(src_sub):
            continue
        dst_sub = os.path.join(dst_bundle_dir, subdir)
        shutil.copytree(src_sub, dst_sub, dirs_exist_ok=True)


def import_image_file_to_bundle(src_path: str, bundle_dir: str) -> str:
    """Copy an image into bundle/images and return its absolute path."""
    bundle_dir = os.path.abspath(bundle_dir)
    src_path = os.path.abspath(src_path)
    if not os.path.isfile(src_path):
        raise FileNotFoundError(f"Image not found: {src_path}")
    if _is_inside_bundle(src_path, bundle_dir):
        return src_path
    images_dir = _ensure_dir(bundle_images_dir(bundle_dir))
    used = {name for name in os.listdir(images_dir)}
    dest_name = _unique_image_name(os.path.basename(src_path), used)
    dest = os.path.join(images_dir, dest_name)
    shutil.copy2(src_path, dest)
    return os.path.abspath(dest)


def _ensure_dir(path: str) -> str:
    os.makedirs(path, exist_ok=True)
    return path


def _is_inside_bundle(path: str, bundle_dir: str) -> bool:
    try:
        return os.path.commonpath(
            [os.path.abspath(path), os.path.abspath(bundle_dir)]
        ) == os.path.abspath(bundle_dir)
    except ValueError:
        return False


def _unique_image_name(filename: str, used: set[str]) -> str:
    if filename not in used:
        used.add(filename)
        return filename
    stem, ext = os.path.splitext(filename)
    index = 2
    while True:
        candidate = f"{stem}_{index}{ext}"
        if candidate not in used:
            used.add(candidate)
            return candidate
        index += 1


def _collect_group_image_paths(group: dict) -> list[str]:
    paths: list[str] = []
    for key in ("images",):
        for value in group.get(key, []) or []:
            if value and str(value).strip():
                paths.append(str(value))
    for mapping in (group.get("image_crops") or {}, group.get("image_overlays") or {}):
        for key in mapping:
            if key and str(key).strip():
                paths.append(str(key))
    return paths


def _rewrite_path(path: str, mapping: dict[str, str]) -> str:
    if not path:
        return path
    return mapping.get(path, path)


def _rewrite_group_image_paths(group: dict, mapping: dict[str, str]) -> dict:
    updated = dict(group)
    updated["images"] = [_rewrite_path(p, mapping) for p in group.get("images", []) or []]

    image_crops = {}
    for key, value in (group.get("image_crops") or {}).items():
        image_crops[_rewrite_path(key, mapping)] = value
    updated["image_crops"] = image_crops

    image_overlays = {}
    for key, value in (group.get("image_overlays") or {}).items():
        image_overlays[_rewrite_path(key, mapping)] = dict(value)
    updated["image_overlays"] = image_overlays
    return updated


def export_groups_images(groups: list[dict], bundle_dir: str) -> list[dict]:
    """Copy referenced images into bundle/images and rewrite paths to relative."""
    bundle_dir = os.path.abspath(bundle_dir)
    images_dir = _ensure_dir(bundle_images_dir(bundle_dir))
    used_names: set[str] = set()
    mapping: dict[str, str] = {}

    for group in groups:
        for src in _collect_group_image_paths(group):
            if src in mapping:
                continue
            rel_candidate = src.replace("\\", "/")
            if not os.path.isabs(src) and not os.path.exists(os.path.join(bundle_dir, rel_candidate)):
                abs_try = os.path.abspath(src)
                if os.path.exists(abs_try):
                    src = abs_try
            if not os.path.isabs(src):
                bundle_rel = os.path.join(bundle_dir, rel_candidate)
                if os.path.exists(bundle_rel):
                    mapping[src] = rel_candidate
                continue
            if not os.path.exists(src):
                print(f"DRAFT_DEBUG: image missing, skipping copy: {src!r}")
                continue
            if _is_inside_bundle(src, bundle_dir):
                rel = os.path.relpath(src, bundle_dir).replace("\\", "/")
                mapping[src] = rel
                continue
            dest_name = _unique_image_name(os.path.basename(src), used_names)
            dest = os.path.join(images_dir, dest_name)
            shutil.copy2(src, dest)
            mapping[src] = f"{IMAGES_SUBDIR}/{dest_name}"

    return [_rewrite_group_image_paths(group, mapping) for group in groups]


def import_groups_images(groups: list[dict], bundle_dir: str) -> list[dict]:
    """Resolve relative image paths to absolute paths inside the bundle."""
    bundle_dir = os.path.abspath(bundle_dir)

    def resolve(path: str) -> str:
        if not path or not str(path).strip():
            return path
        normalized = str(path).replace("\\", "/")
        if os.path.isabs(path) and os.path.exists(path):
            return os.path.abspath(path)
        rel = os.path.join(bundle_dir, normalized)
        if os.path.exists(rel):
            return os.path.abspath(rel)
        basename = os.path.basename(normalized)
        fallback = os.path.join(bundle_dir, IMAGES_SUBDIR, basename)
        if os.path.exists(fallback):
            return os.path.abspath(fallback)
        legacy_audio_style = os.path.join(os.path.dirname(bundle_dir), basename)
        if os.path.exists(legacy_audio_style):
            return os.path.abspath(legacy_audio_style)
        return path

    resolved: dict[str, str] = {}

    def map_path(path: str) -> str:
        if path in resolved:
            return resolved[path]
        resolved[path] = resolve(path)
        return resolved[path]

    imported = []
    for group in groups:
        remap = {old: map_path(old) for old in _collect_group_image_paths(group)}
        imported.append(_rewrite_group_image_paths(group, remap))
    return imported


