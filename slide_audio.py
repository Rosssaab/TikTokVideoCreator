"""Per-slide audio paths, silent placeholders, and Clipchamp export helpers."""

from __future__ import annotations

import os
import shutil
import wave
import struct
from typing import Iterator

def resolve_audio_path(requested_path: str) -> str | None:
    """Return usable audio file (.wav preferred, .mp3 sibling fallback)."""
    if os.path.exists(requested_path) and os.path.getsize(requested_path) > 0:
        return requested_path
    mp3_path = os.path.splitext(requested_path)[0] + ".mp3"
    if os.path.exists(mp3_path) and os.path.getsize(mp3_path) > 0:
        return mp3_path
    return None


def slide_text_from_overlay(overlay: dict) -> str:
    from slide_text_layout import normalize_texts_boxes

    texts, _ = normalize_texts_boxes(overlay)
    return (texts[0] or "").strip()


def iter_slides(video_groups_data: list) -> Iterator[dict]:
    """Yield slide dicts: group_idx, img_idx, text, label (one per image)."""
    for group_idx, group_data in enumerate(video_groups_data):
        overlays = group_data.get("image_overlays", {})
        images = group_data.get("images", [])
        if images:
            for img_idx, img_path in enumerate(images):
                ov = overlays.get(img_path, {}) if overlays else {}
                text = slide_text_from_overlay(ov) if ov else ""
                if not text:
                    text = (ov.get("voice_transcript") or "").strip()
                if not text:
                    text = os.path.basename(img_path)
                yield {
                    "group_idx": group_idx,
                    "img_idx": img_idx,
                    "text": text,
                    "label": f"Slide {group_idx + 1}.{img_idx + 1}",
                    "image_path": img_path,
                }
        else:
            text = (group_data.get("text", "") or "").strip()
            if text:
                yield {
                    "group_idx": group_idx,
                    "img_idx": None,
                    "text": text,
                    "label": f"Group {group_idx + 1}",
                }


def wav_folder_for_group_data(group_data: dict, editor_group_idx: int) -> tuple[str | None, int]:
    """
    Return (wav_folder, audio_group_index) for a group dict from get_group_data().

    When each editor group has its own draft bundle, audio_group_index is 0.
    When several groups share one bundle, audio_group_index matches the editor index.
    """
    bundle_dir = (group_data or {}).get("bundle_dir")
    if bundle_dir:
        from draft_bundle import bundle_audio_dir
        from voice_session import group_voice_dir

        shared = bool(group_data.get("shared_bundle"))
        audio_idx = editor_group_idx if shared else int(group_data.get("audio_group_index", 0))
        return group_voice_dir(bundle_audio_dir(bundle_dir), audio_idx), audio_idx
    wav_folder = (group_data or {}).get("wav_folder")
    if wav_folder:
        return wav_folder, editor_group_idx
    return None, editor_group_idx


def slide_storage_path(wav_folder: str, group_idx: int, img_idx: int | None = None) -> str:
    if img_idx is not None:
        return os.path.join(wav_folder, f"audio_group_{group_idx}_img_{img_idx}.wav")
    return os.path.join(wav_folder, f"audio_group_{group_idx}.wav")


def _legacy_flat_audio_dir(wav_folder: str) -> str | None:
    """
    Older drafts stored WAVs directly under bundle/audio/, not audio/group_N/.
    """
    wav_folder = os.path.abspath(wav_folder)
    if os.path.basename(wav_folder).startswith("group_"):
        parent = os.path.dirname(wav_folder)
        if os.path.isdir(parent):
            return parent
    return None


def _candidate_slide_audio_dirs(wav_folder: str, group_idx: int | None = None) -> list[str]:
    """Playback / import lookup — flat bundle audio only (no audio/group_N/)."""
    _ = group_idx
    wav_folder = os.path.abspath(wav_folder)
    dirs = [wav_folder]
    legacy = _legacy_flat_audio_dir(wav_folder)
    if legacy and legacy not in dirs:
        dirs.append(legacy)
    return dirs


def resolve_slide_audio(wav_folder: str, group_idx: int, img_idx: int | None = None) -> str | None:
    for folder in _candidate_slide_audio_dirs(wav_folder, group_idx):
        resolved = resolve_audio_path(slide_storage_path(folder, group_idx, img_idx))
        if resolved:
            return resolved
    return None


def _slide_has_export_voice(group_data: dict, img_idx: int) -> bool:
    """True when this slide has caption/voice metadata for the current image."""
    images = group_data.get("images", [])
    if img_idx < 0 or img_idx >= len(images):
        return False
    img_path = images[img_idx]
    overlays = group_data.get("image_overlays", {})
    ov = overlays.get(img_path, {}) if overlays else {}
    if ov:
        from slide_text_layout import normalize_texts_boxes

        texts, _ = normalize_texts_boxes(ov)
        if any(str(t).strip() for t in texts):
            return True
        if (ov.get("voice_transcript") or "").strip():
            return True
        if ov.get("word_timings"):
            return True
        return False
    if img_idx == 0 and (group_data.get("text") or "").strip():
        return True
    return False


def slide_export_audio_path(
    group_data: dict,
    editor_group_idx: int,
    img_idx: int | None = None,
) -> str | None:
    """
    Audio for video export — flat bundle/audio/ only, matched to the current slide.
    Ignores orphan WAVs left in old audio/group_N/ folders or from removed captions.
    """
    wav_folder, audio_idx = wav_folder_for_group_data(group_data, editor_group_idx)
    if not wav_folder or img_idx is None:
        return None
    if not _slide_has_export_voice(group_data, img_idx):
        return None
    return resolve_audio_path(slide_storage_path(wav_folder, audio_idx, img_idx))


def resolve_playback_audio(wav_folder: str, group_idx: int, img_idx: int | None = None) -> str | None:
    """Best path for listening — prefer the main slide WAV used in the video."""
    from audio_convert import is_audible_wav, wav_peak_level
    from slide_voice import raw_audio_path

    resolved = resolve_slide_audio(wav_folder, group_idx, img_idx)
    main = resolved or slide_storage_path(wav_folder, group_idx, img_idx)
    raw = raw_audio_path(main) if main else ""
    raw_ok = bool(raw and os.path.exists(raw) and os.path.getsize(raw) > 44)
    main_peak = wav_peak_level(resolved) if resolved else 0.0
    raw_peak = wav_peak_level(raw) if raw_ok else 0.0

    if resolved and is_audible_wav(resolved, min_peak=0.008):
        return resolved
    if raw_ok and is_audible_wav(raw, min_peak=0.008):
        return raw
    if raw_ok and raw_peak > max(main_peak, 0.008):
        return raw
    return resolved


def slide_has_recording(wav_folder: str, group_idx: int, img_idx: int | None = None) -> bool:
    resolved = resolve_slide_audio(wav_folder, group_idx, img_idx)
    return bool(resolved and os.path.getsize(resolved) > 0)


def create_silent_wav(path: str, duration: float, sample_rate: int = 44100) -> str:
    duration = max(0.1, float(duration))
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    nframes = int(sample_rate * duration)
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(struct.pack("<h", 0) * nframes)
    return path


def clipchamp_slide_filename(slide_number: int) -> str:
    return f"slide_{slide_number:03d}.wav"


def _copy_audio_to_wav(src: str, dst: str) -> None:
    os.makedirs(os.path.dirname(dst) or ".", exist_ok=True)
    if src.lower().endswith(".wav"):
        shutil.copy2(src, dst)
        return
    try:
        from moviepy import AudioFileClip

        clip = AudioFileClip(src)
        clip.write_audiofile(dst, logger=None)
        clip.close()
    except Exception:
        shutil.copy2(src, dst)


def export_clipchamp_audio_folder(
    video_output_path: str,
    video_groups_data: list,
    wav_folder: str,
    default_duration: float = 3.0,
) -> str:
    """Export one audio file per slide for Clipchamp editing."""
    base = os.path.splitext(video_output_path)[0]
    out_dir = f"{base}_clipchamp_audio"
    os.makedirs(out_dir, exist_ok=True)

    manifest_lines = [
        "Clipchamp audio — one file per slide",
        "Import the silent video, then add each audio file on the matching slide.",
        "",
    ]

    for slide_number, slide in enumerate(iter_slides(video_groups_data), start=1):
        dst = os.path.join(out_dir, clipchamp_slide_filename(slide_number))
        src = resolve_slide_audio(wav_folder, slide["group_idx"], slide.get("img_idx"))
        if src and os.path.getsize(src) > 0:
            _copy_audio_to_wav(src, dst)
            status = "your recording"
        else:
            create_silent_wav(dst, default_duration)
            status = f"silent placeholder ({default_duration:.1f}s)"

        preview = slide["text"].replace("\n", " ")[:100]
        manifest_lines.append(f"{clipchamp_slide_filename(slide_number)} — {status}")
        manifest_lines.append(f"  {preview}")
        manifest_lines.append("")

    readme_path = os.path.join(out_dir, "README.txt")
    with open(readme_path, "w", encoding="utf-8") as f:
        f.write("\n".join(manifest_lines))

    return out_dir
