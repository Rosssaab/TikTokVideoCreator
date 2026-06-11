"""Persisted microphone enhancement settings (app_settings.voice_recording.enhancement)."""

from __future__ import annotations

import json
import os

SETTINGS_PATH = os.path.join(os.path.dirname(__file__), "app_settings.json")

DEFAULT_VOICE_ENHANCEMENT: dict = {
    "enabled": True,
    "gain": 1.0,
    "output_gain": 3.5,
    "noise_reduction": 50,
    "highpass_enabled": True,
    "highpass_hz": 100,
    "noise_gate": 18,
    "echo_reduction": 45,
    "compressor": True,
}


def _clamp(value, low, high):
    return max(low, min(high, value))


def normalize_voice_enhancement(data: dict | None) -> dict:
    src = dict(DEFAULT_VOICE_ENHANCEMENT)
    if not data:
        return src
    src["enabled"] = bool(data.get("enabled", src["enabled"]))
    src["gain"] = _clamp(float(data.get("gain", src["gain"])), 0.25, 3.0)
    src["output_gain"] = _clamp(float(data.get("output_gain", src["output_gain"])), 0.5, 8.0)
    src["noise_reduction"] = _clamp(int(data.get("noise_reduction", src["noise_reduction"])), 0, 100)
    src["highpass_enabled"] = bool(data.get("highpass_enabled", src["highpass_enabled"]))
    src["highpass_hz"] = _clamp(int(data.get("highpass_hz", src["highpass_hz"])), 40, 300)
    src["noise_gate"] = _clamp(int(data.get("noise_gate", src["noise_gate"])), 0, 80)
    src["echo_reduction"] = _clamp(int(data.get("echo_reduction", src["echo_reduction"])), 0, 100)
    src["compressor"] = bool(data.get("compressor", src["compressor"]))
    return src


def load_voice_enhancement() -> dict:
    if not os.path.exists(SETTINGS_PATH):
        return dict(DEFAULT_VOICE_ENHANCEMENT)
    try:
        with open(SETTINGS_PATH, encoding="utf-8") as f:
            data = json.load(f)
        app = data.get("app_settings", {})
        if "voice_enhancement" in app:
            return normalize_voice_enhancement(app["voice_enhancement"])
        voice = app.get("voice_recording", {})
        return normalize_voice_enhancement(voice.get("enhancement"))
    except Exception:
        return dict(DEFAULT_VOICE_ENHANCEMENT)


def save_voice_enhancement(settings: dict) -> None:
    data: dict = {}
    if os.path.exists(SETTINGS_PATH):
        try:
            with open(SETTINGS_PATH, encoding="utf-8") as f:
                data = json.load(f)
        except Exception:
            data = {}
    app_settings = data.setdefault("app_settings", {})
    voice = app_settings.setdefault("voice_recording", {})
    voice["enhancement"] = normalize_voice_enhancement(settings)
    with open(SETTINGS_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
