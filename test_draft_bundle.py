"""Tests for self-contained draft bundle folders."""

import json
import os
import shutil
import tempfile
import wave

from draft_bundle import (
    DRAFT_JSON_NAME,
    bundle_audio_dir,
    bundle_images_dir,
    bundle_root_from_json,
    export_groups_images,
    import_groups_images,
    prepare_draft_save_path,
)


def _write_wav(path: str) -> None:
    import struct

    with wave.open(path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(44100)
        wf.writeframes(struct.pack("<h", 0) * 100)


def test_prepare_and_export_import_roundtrip():
    with tempfile.TemporaryDirectory() as tmp:
        src_image = os.path.join(tmp, "photo.jpg")
        with open(src_image, "wb") as handle:
            handle.write(b"fakejpg")

        bundle_dir, json_path = prepare_draft_save_path(os.path.join(tmp, "MyDraft.json"))
        assert bundle_dir.endswith(os.path.join("MyDraft"))
        assert json_path.endswith(os.path.join("MyDraft", DRAFT_JSON_NAME))

        groups = [{
            "images": [src_image],
            "image_crops": {src_image: {"left": 0.0, "top": 0.0, "right": 1.0, "bottom": 1.0}},
            "image_overlays": {src_image: {"texts": ["hello"], "text": "hello"}},
            "text": "hello",
        }]
        exported = export_groups_images(groups, bundle_dir)
        assert exported[0]["images"][0].startswith("images/")
        assert os.path.exists(os.path.join(bundle_dir, exported[0]["images"][0]))

        audio_dir = bundle_audio_dir(bundle_dir)
        os.makedirs(audio_dir, exist_ok=True)
        _write_wav(os.path.join(audio_dir, "audio_group_0_img_0.wav"))

        with open(json_path, "w", encoding="utf-8") as handle:
            json.dump({"groups": exported, "voice_audio_folder": "audio"}, handle)

        loaded_groups = import_groups_images(exported, bundle_root_from_json(json_path))
        assert os.path.exists(loaded_groups[0]["images"][0])
        assert loaded_groups[0]["text"] == "hello"


def test_legacy_flat_audio_resolution():
    from slide_audio import resolve_slide_audio
    from voice_session import group_voice_dir

    with tempfile.TemporaryDirectory() as tmp:
        bundle_dir = os.path.join(tmp, "MyDraft")
        audio_dir = bundle_audio_dir(bundle_dir)
        os.makedirs(audio_dir, exist_ok=True)
        _write_wav(os.path.join(audio_dir, "audio_group_0_img_0.wav"))

        flat = group_voice_dir(audio_dir, 0)
        assert flat == os.path.abspath(audio_dir)
        assert resolve_slide_audio(flat, 0, 0) == os.path.abspath(
            os.path.join(audio_dir, "audio_group_0_img_0.wav")
        )

        # Stale audio/group_0/ files must not be picked up for export or playback.
        legacy_nested = os.path.join(audio_dir, "group_0")
        os.makedirs(legacy_nested, exist_ok=True)
        _write_wav(os.path.join(legacy_nested, "audio_group_0_img_1.wav"))
        assert resolve_slide_audio(flat, 0, 1) is None

        from slide_audio import slide_export_audio_path

        group = {
            "images": ["images/a.jpg"],
            "image_overlays": {"images/a.jpg": {"texts": ["hello"], "text": "hello"}},
            "bundle_dir": bundle_dir,
        }
        assert slide_export_audio_path(group, 0, 1) is None


if __name__ == "__main__":
    test_prepare_and_export_import_roundtrip()
    test_legacy_flat_audio_resolution()
    print("ok")
