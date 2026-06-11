"""Offline speech-to-text fallback (Vosk) when cloud recognition fails."""

from __future__ import annotations

import json
import os
import shutil
import tempfile
import threading
import wave
import zipfile
from urllib.request import urlretrieve

MODEL_NAME = "vosk-model-small-en-us-0.15"
MODEL_URL = f"https://alphacephei.com/vosk/models/{MODEL_NAME}.zip"
MODEL_ROOT = os.path.join(os.path.dirname(__file__), "models")
MODEL_PATH = os.path.join(MODEL_ROOT, MODEL_NAME)

_model = None
_model_lock = threading.Lock()


def model_is_ready() -> bool:
    return os.path.isdir(MODEL_PATH) and os.path.isfile(os.path.join(MODEL_PATH, "am", "final.mdl"))


def ensure_model(progress=None) -> str:
    """Download and extract the small English Vosk model if needed."""
    if model_is_ready():
        return MODEL_PATH
    os.makedirs(MODEL_ROOT, exist_ok=True)
    zip_path = os.path.join(MODEL_ROOT, f"{MODEL_NAME}.zip")

    def _report(msg: str) -> None:
        print(f"VOICE_DEBUG: {msg}")
        if progress:
            progress(msg)

    _report("Downloading offline speech model (one-time, ~40 MB)...")
    urlretrieve(MODEL_URL, zip_path)
    extract_dir = tempfile.mkdtemp(prefix="vosk_extract_", dir=MODEL_ROOT)
    try:
        with zipfile.ZipFile(zip_path, "r") as zf:
            zf.extractall(extract_dir)
        extracted = os.path.join(extract_dir, MODEL_NAME)
        if not os.path.isdir(extracted):
            raise RuntimeError("Vosk model archive had unexpected layout")
        if os.path.isdir(MODEL_PATH):
            shutil.rmtree(MODEL_PATH)
        shutil.move(extracted, MODEL_PATH)
    finally:
        shutil.rmtree(extract_dir, ignore_errors=True)
        if os.path.exists(zip_path):
            os.remove(zip_path)
    _report(f"Offline speech model ready at {MODEL_PATH}")
    return MODEL_PATH


def _get_model():
    global _model
    if _model is None:
        with _model_lock:
            if _model is None:
                from vosk import Model

                ensure_model()
                _model = Model(MODEL_PATH)
    return _model


def transcribe_wav(path: str) -> tuple[str, list[dict]] | None:
    """Return (text, word_entries) or None if Vosk cannot transcribe."""
    if not path or not os.path.exists(path) or os.path.getsize(path) <= 44:
        return None
    try:
        from vosk import KaldiRecognizer
    except ImportError as exc:
        print(f"VOICE_DEBUG: Vosk not installed: {exc}")
        return None

    try:
        with wave.open(path, "rb") as wf:
            if wf.getsampwidth() != 2:
                return None
            channels = wf.getnchannels()
            rate = wf.getframerate()
            recognizer = KaldiRecognizer(_get_model(), rate)
            recognizer.SetWords(True)
            while True:
                data = wf.readframes(4000)
                if not data:
                    break
                if channels > 1:
                    import numpy as np

                    samples = np.frombuffer(data, dtype=np.int16)
                    samples = samples.reshape(-1, channels).mean(axis=1).astype(np.int16)
                    data = samples.tobytes()
                recognizer.AcceptWaveform(data)
        payload = json.loads(recognizer.FinalResult())
        text = (payload.get("text") or "").strip()
        if not text:
            return None
        return text, payload.get("result") or []
    except Exception as exc:
        print(f"VOICE_DEBUG: Vosk transcription failed: {exc}")
        return None
