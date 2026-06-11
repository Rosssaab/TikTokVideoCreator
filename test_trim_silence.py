"""Tests for leading/trailing silence trimming."""

import os
import tempfile
import wave

import numpy as np

from audio_convert import trim_silence_edges


def _write_wav(path: str, samples: np.ndarray, rate: int = 44100) -> None:
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(rate)
        wf.writeframes(samples.astype(np.int16).tobytes())


def test_trim_silence_edges():
    rate = 44100
    silence = np.zeros(rate, dtype=np.int16)
    tone = (np.sin(np.linspace(0, 40 * np.pi, rate)) * 20000).astype(np.int16)
    samples = np.concatenate([silence, tone, silence, tone // 2, silence])
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "clip.wav")
        _write_wav(path, samples, rate)
        _, trim_start, trim_end = trim_silence_edges(path)
        # 1s leading silence -> keep 0.5s, trim ~0.5s from start
        assert 0.4 < trim_start < 0.6
        assert trim_end > 0.4
        with wave.open(path, "rb") as wf:
            duration = wf.getnframes() / rate
        assert duration < len(samples) / rate - 0.5


if __name__ == "__main__":
    test_trim_silence_edges()
    print("ok")
