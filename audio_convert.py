"""Convert recorded/imported audio to PCM WAV for playback and speech APIs."""

from __future__ import annotations

import os
import wave

import numpy as np


def is_pcm_wav(path: str) -> bool:
    try:
        with wave.open(path, "rb") as wf:
            return wf.getnchannels() > 0 and wf.getsampwidth() > 0 and wf.getframerate() > 0
    except Exception:
        return False


def normalize_to_pcm_wav(path: str, sample_rate: int = 44100) -> str:
    """Rewrite *path* as 16-bit mono/stereo PCM WAV if it is not already."""
    if not path or not os.path.exists(path) or os.path.getsize(path) == 0:
        raise FileNotFoundError(f"Audio file not found: {path}")

    if is_pcm_wav(path):
        return path

    tmp = f"{path}.tmp.wav"
    try:
        from moviepy import AudioFileClip

        clip = AudioFileClip(path)
        clip.write_audiofile(
            tmp,
            fps=sample_rate,
            nbytes=2,
            codec="pcm_s16le",
            logger=None,
        )
        clip.close()
        os.replace(tmp, path)
        return path
    except Exception as exc:
        if os.path.exists(tmp):
            os.remove(tmp)
        raise RuntimeError(f"Could not convert audio to WAV: {exc}") from exc


def wav_peak_level(path: str) -> float:
    """Return peak sample level 0.0–1.0 for a 16-bit PCM WAV."""
    if not path or not os.path.exists(path) or os.path.getsize(path) <= 44:
        return 0.0
    try:
        with wave.open(path, "rb") as wf:
            if wf.getsampwidth() != 2:
                return 0.0
            channels = wf.getnchannels()
            frames = wf.readframes(wf.getnframes())
        if not frames:
            return 0.0
        samples = np.frombuffer(frames, dtype=np.int16)
        if channels > 1:
            samples = samples.reshape(-1, channels).mean(axis=1).astype(np.int16)
        peak = int(np.max(np.abs(samples))) if samples.size else 0
        return min(1.0, peak / 32768.0)
    except Exception:
        return 0.0


def is_audible_wav(path: str, min_peak: float = 0.015) -> bool:
    return wav_peak_level(path) >= min_peak


def trim_silence_edges(
    path: str,
    *,
    threshold_ratio: float = 0.03,
    min_threshold: float = 0.006,
    window_ms: float = 20.0,
    pad_start_ms: float = 500.0,
    pad_end_ms: float = 500.0,
    min_duration_ms: float = 400.0,
) -> tuple[str, float, float]:
    """
    Remove leading/trailing silence from a PCM WAV in place.

    Keeps *pad_start_ms* / *pad_end_ms* of audio (typically room tone) before
    and after detected speech so words are not clipped.

    Returns (path, seconds_trimmed_from_start, seconds_trimmed_from_end).
    """
    if not path or not os.path.exists(path) or os.path.getsize(path) <= 44:
        return path, 0.0, 0.0

    with wave.open(path, "rb") as wf:
        channels = wf.getnchannels()
        sample_width = wf.getsampwidth()
        rate = wf.getframerate() or 44100
        frames = wf.readframes(wf.getnframes())

    if sample_width != 2 or not frames:
        return path, 0.0, 0.0

    samples = np.frombuffer(frames, dtype=np.int16)
    if channels > 1:
        mono = samples.reshape(-1, channels).mean(axis=1).astype(np.int16)
    else:
        mono = samples

    total_samples = len(mono)
    if total_samples < max(1, int(rate * min_duration_ms / 1000)):
        return path, 0.0, 0.0

    window = max(1, int(rate * window_ms / 1000.0))
    hop = max(1, window // 2)
    levels: list[float] = []
    for start in range(0, total_samples - window + 1, hop):
        chunk = mono[start : start + window].astype(np.float32)
        rms = float(np.sqrt(np.mean(chunk * chunk))) / 32768.0
        levels.append(rms)

    if not levels:
        return path, 0.0, 0.0

    peak_level = max(levels)
    threshold = max(min_threshold, peak_level * threshold_ratio)

    first_window = next((i for i, level in enumerate(levels) if level >= threshold), None)
    last_window = next((i for i in range(len(levels) - 1, -1, -1) if levels[i] >= threshold), None)
    if first_window is None or last_window is None or last_window < first_window:
        return path, 0.0, 0.0

    pad_start = int(rate * pad_start_ms / 1000.0)
    pad_end = int(rate * pad_end_ms / 1000.0)
    min_samples = int(rate * min_duration_ms / 1000.0)

    speech_start = max(0, first_window * hop - pad_start)
    speech_end = min(total_samples, last_window * hop + window + pad_end)
    if speech_end - speech_start < min_samples:
        return path, 0.0, 0.0
    if speech_start <= 0 and speech_end >= total_samples:
        return path, 0.0, 0.0

    trimmed_start_sec = speech_start / rate
    trimmed_end_sec = (total_samples - speech_end) / rate

    if channels > 1:
        trimmed = samples.reshape(-1, channels)[speech_start:speech_end].reshape(-1)
    else:
        trimmed = samples[speech_start:speech_end]

    tmp = f"{path}.trim.wav"
    with wave.open(tmp, "wb") as wf:
        wf.setnchannels(channels)
        wf.setsampwidth(sample_width)
        wf.setframerate(rate)
        wf.writeframes(trimmed.tobytes())
    os.replace(tmp, path)
    return path, trimmed_start_sec, trimmed_end_sec


def prepare_slide_recording(path: str, sample_rate: int = 44100) -> tuple[str, float, float]:
    """Normalize PCM WAV and trim silence before/after speech."""
    normalize_to_pcm_wav(path, sample_rate)
    return trim_silence_edges(path)
