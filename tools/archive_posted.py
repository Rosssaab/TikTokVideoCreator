#!/usr/bin/env python3
"""Mark a video as posted and move MP4 + manifest from outbox/ready to outbox/posted."""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
READY = ROOT / "outbox" / "ready"
POSTED = ROOT / "outbox" / "posted"


def _utc_now() -> str:
    return (
        datetime.now(timezone.utc)
        .replace(microsecond=0)
        .isoformat()
        .replace("+00:00", "Z")
    )


def find_manifest(manifest_id: str, *, ready_dir: Path) -> Path:
    direct = ready_dir / f"{manifest_id}.json"
    if direct.is_file():
        return direct
    matches = list(ready_dir.glob(f"{manifest_id}*.json"))
    if len(matches) == 1:
        return matches[0]
    if len(matches) > 1:
        raise FileNotFoundError(
            f"Multiple manifests match '{manifest_id}': "
            + ", ".join(p.name for p in matches)
        )
    raise FileNotFoundError(f"No manifest in {ready_dir} for id '{manifest_id}'")


def archive(
    manifest_path: Path,
    *,
    ready_dir: Path,
    posted_dir: Path,
    tiktok_post_id: str | None = None,
    dry_run: bool = False,
) -> None:
    data = json.loads(manifest_path.read_text(encoding="utf-8-sig"))
    video_name = str(data.get("video_file") or "")
    if not video_name:
        raise ValueError(f"{manifest_path.name}: missing video_file")

    video_path = manifest_path.parent / video_name
    if not video_path.is_file():
        raise FileNotFoundError(f"Video not found: {video_path}")

    posted_dir.mkdir(parents=True, exist_ok=True)
    dest_json = posted_dir / manifest_path.name
    dest_video = posted_dir / video_name

    data["status"] = "posted"
    data["posted_at"] = _utc_now()
    if tiktok_post_id:
        data["tiktok_post_id"] = tiktok_post_id

    if dry_run:
        print(f"Would move {manifest_path.name} + {video_name} -> {posted_dir}")
        print(f"Would set status=posted posted_at={data['posted_at']}")
        return

    dest_json.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    shutil.move(str(video_path), str(dest_video))
    manifest_path.unlink()
    print(f"Archived to {posted_dir}")
    print(f"  {dest_video.name}")
    print(f"  {dest_json.name}")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Move a ready video + manifest to outbox/posted after TikTok upload."
    )
    parser.add_argument(
        "id",
        help="Manifest id (e.g. pl-section21-basics-20260601-01) or path to .json",
    )
    parser.add_argument(
        "--ready-dir",
        type=Path,
        default=READY,
        help=f"Source folder (default: {READY})",
    )
    parser.add_argument(
        "--posted-dir",
        type=Path,
        default=POSTED,
        help=f"Destination folder (default: {POSTED})",
    )
    parser.add_argument(
        "--tiktok-post-id",
        default="",
        help="Optional TikTok post id to store in manifest",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show what would happen without moving files",
    )
    args = parser.parse_args()

    ready_dir = args.ready_dir.expanduser().resolve()
    posted_dir = args.posted_dir.expanduser().resolve()

    arg = args.id.strip()
    if arg.endswith(".json"):
        manifest_path = Path(arg).expanduser().resolve()
    else:
        try:
            manifest_path = find_manifest(arg, ready_dir=ready_dir)
        except FileNotFoundError as exc:
            print(exc, file=sys.stderr)
            return 1

    if not manifest_path.is_file():
        print(f"Manifest not found: {manifest_path}", file=sys.stderr)
        return 1

    try:
        archive(
            manifest_path,
            ready_dir=ready_dir,
            posted_dir=posted_dir,
            tiktok_post_id=args.tiktok_post_id.strip() or None,
            dry_run=args.dry_run,
        )
    except (ValueError, FileNotFoundError) as exc:
        print(exc, file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
