#!/usr/bin/env python3
"""Validate PocketLawyer-TikTok manifest JSON files."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

REQUIRED = ("id", "video_file", "title", "caption", "status")
OPTIONAL = (
    "hashtags",
    "topic",
    "duration_seconds",
    "created_at",
    "posted_at",
    "tiktok_post_id",
    "notes",
)
ALLOWED_STATUS = frozenset({"draft", "ready", "posted", "failed"})
ID_RE = re.compile(r"^pl-[a-z0-9]+(?:-[a-z0-9]+)*-\d{8}-\d{2}$")


def _load(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"{path}: invalid JSON — {exc}") from exc
    if not isinstance(data, dict):
        raise ValueError(f"{path}: root must be a JSON object")
    return data


def validate_manifest(path: Path, *, check_video: bool = True) -> list[str]:
    """Return a list of error messages (empty if valid)."""
    errors: list[str] = []
    if not path.is_file():
        return [f"Not a file: {path}"]

    try:
        data = _load(path)
    except ValueError as exc:
        return [str(exc)]

    for key in REQUIRED:
        if key not in data or data[key] in (None, ""):
            errors.append(f"{path.name}: missing or empty '{key}'")

    vid_id = str(data.get("id") or "")
    if vid_id and not ID_RE.match(vid_id):
        errors.append(
            f"{path.name}: id should match pl-{{slug}}-{{YYYYMMDD}}-{{seq}} "
            f"(e.g. pl-section21-basics-20260601-01)"
        )

    status = str(data.get("status") or "")
    if status and status not in ALLOWED_STATUS:
        errors.append(f"{path.name}: status must be one of {sorted(ALLOWED_STATUS)}")

    video_file = str(data.get("video_file") or "")
    if video_file:
        video_path = path.parent / video_file
        if check_video and not video_path.is_file():
            errors.append(f"{path.name}: video not found — {video_path}")

    if data.get("id") and data.get("video_file"):
        stem = Path(video_file).stem
        if vid_id != stem:
            errors.append(
                f"{path.name}: id '{vid_id}' should match video_file stem '{stem}'"
            )

    hashtags = data.get("hashtags")
    if hashtags is not None and not isinstance(hashtags, list):
        errors.append(f"{path.name}: hashtags must be a list of strings")

    duration = data.get("duration_seconds")
    if duration is not None:
        try:
            n = int(duration)
            if n < 1 or n > 600:
                errors.append(f"{path.name}: duration_seconds out of range (1–600)")
        except (TypeError, ValueError):
            errors.append(f"{path.name}: duration_seconds must be an integer")

    return errors


def collect_paths(target: Path) -> list[Path]:
    if target.is_file():
        return [target]
    if target.is_dir():
        return sorted(target.glob("*.json"))
    return []


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate TikTok manifest JSON files.")
    parser.add_argument(
        "paths",
        nargs="+",
        type=Path,
        help="Manifest .json file or directory (e.g. outbox/ready)",
    )
    parser.add_argument(
        "--no-video-check",
        action="store_true",
        help="Skip checking that video_file exists on disk",
    )
    args = parser.parse_args()

    manifests: list[Path] = []
    for p in args.paths:
        manifests.extend(collect_paths(p.expanduser().resolve()))

    if not manifests:
        print("No manifest .json files found.", file=sys.stderr)
        return 1

    all_errors: list[str] = []
    ok = 0
    for path in manifests:
        errs = validate_manifest(path, check_video=not args.no_video_check)
        if errs:
            all_errors.extend(errs)
        else:
            ok += 1
            print(f"OK  {path}")

    if all_errors:
        print(file=sys.stderr)
        for err in all_errors:
            print(f"ERR {err}", file=sys.stderr)
        print(
            f"\n{ok} valid, {len(manifests) - ok} invalid (of {len(manifests)} file(s)).",
            file=sys.stderr,
        )
        return 1

    print(f"\nAll {ok} manifest(s) valid.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
