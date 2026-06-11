"""Post-process recorded voice WAVs — noise gate, echo reduction, normalization."""

from __future__ import annotations

import os
import shutil
import subprocess
import wave

import numpy as np

from voice_audio_settings import DEFAULT_VOICE_ENHANCEMENT, normalize_voice_enhancement


def _ffmpeg_exe() -> str | None:
    try:
        from imageio_ffmpeg import get_ffmpeg_exe

        path = get_ffmpeg_exe()
        if path and os.path.isfile(path):
            return path
    except Exception:
        pass
    return shutil.which("ffmpeg")


def _read_wav(path: str) -> tuple[np.ndarray, int, int]:
    with wave.open(path, "rb") as wf:
        channels = wf.getnchannels()
        sample_width = wf.getsampwidth()
        rate = wf.getframerate()
        frames = wf.readframes(wf.getnframes())
    if sample_width != 2:
        raise ValueError(f"Unsupported sample width: {sample_width}")
    samples = np.frombuffer(frames, dtype=np.int16).astype(np.float32)
    if channels > 1:
        samples = samples.reshape(-1, channels).mean(axis=1)
    return samples / 32768.0, rate, 1


def _write_wav(path: str, samples: np.ndarray, rate: int) -> None:
    clipped = np.clip(samples, -1.0, 1.0)
    pcm = (clipped * 32767.0).astype(np.int16)
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(rate)
        wf.writeframes(pcm.tobytes())


def _highpass(samples: np.ndarray, rate: int, cutoff: float) -> np.ndarray:
    if cutoff <= 0 or len(samples) < 2:
        return samples
    rc = 1.0 / (2.0 * np.pi * cutoff)
    dt = 1.0 / rate
    alpha = rc / (rc + dt)
    out = np.empty_like(samples)
    prev_y = 0.0
    prev_x = samples[0]
    for i, x in enumerate(samples):
        y = alpha * (prev_y + x - prev_x)
        out[i] = y
        prev_y, prev_x = y, x
    return out


def _noise_gate(samples: np.ndarray, rate: int, threshold_pct: int) -> np.ndarray:
    if threshold_pct <= 0:
        return samples
    threshold = (threshold_pct / 100.0) * 0.35
    attack = max(1, int(rate * 0.004))
    release = max(1, int(rate * 0.12))
    env = np.abs(samples)
    gain = np.ones_like(samples)
    current = 1.0
    for i, level in enumerate(env):
        target = 1.0 if level >= threshold else 0.0
        if target < current:
            step = 1.0 / attack
        else:
            step = 1.0 / release
        if target < current:
            current = max(target, current - step)
        else:
            current = min(target, current + step)
        gain[i] = current
    return samples * gain


def _spectral_denoise(samples: np.ndarray, rate: int, strength_pct: int) -> np.ndarray:
    if strength_pct <= 0 or len(samples) < rate // 4:
        return samples
    n_fft = 1024
    hop = n_fft // 4
    window = np.hanning(n_fft)
    noise_frames = max(1, min(8, len(samples) // (hop * 4)))
    noise_mag = None
    output = np.zeros(len(samples) + n_fft, dtype=np.float64)
    weight = np.zeros_like(output)
    strength = strength_pct / 100.0
    for start in range(0, len(samples) - n_fft, hop):
        chunk = samples[start : start + n_fft]
        if len(chunk) < n_fft:
            chunk = np.pad(chunk, (0, n_fft - len(chunk)))
        spectrum = np.fft.rfft(chunk * window)
        mag = np.abs(spectrum)
        if start // hop < noise_frames:
            noise_mag = mag if noise_mag is None else np.maximum(noise_mag, mag * 0.5)
            continue
        if noise_mag is None:
            noise_mag = mag * 0.2
        cleaned = np.maximum(mag - noise_mag * strength * 1.8, mag * (1.0 - strength * 0.85))
        phase = np.exp(1j * np.angle(spectrum))
        restored = np.fft.irfft(cleaned * phase, n=n_fft) * window
        output[start : start + n_fft] += restored
        weight[start : start + n_fft] += window
    weight = np.maximum(weight, 1e-6)
    result = output[: len(samples)] / weight[: len(samples)]
    return result.astype(np.float32)


def _reduce_echo(samples: np.ndarray, rate: int, amount_pct: int) -> np.ndarray:
    if amount_pct <= 0 or len(samples) < rate // 2:
        return samples
    amount = amount_pct / 100.0
    tail = samples[len(samples) // 2 :]
    if len(tail) < 32:
        return samples
    corr = np.correlate(tail, tail, mode="full")
    mid = len(corr) // 2
    search = corr[mid + int(rate * 0.02) : mid + int(rate * 0.25)]
    if search.size == 0:
        return samples
    delay = int(np.argmax(search)) + int(rate * 0.02)
    if delay <= 0 or delay >= len(samples):
        return samples
    wet = np.zeros_like(samples)
    wet[delay:] = samples[:-delay] * (0.25 + amount * 0.45)
    return samples - wet * amount


def _apply_gain_and_limiter(
    samples: np.ndarray,
    gain: float,
    use_compressor: bool,
    output_gain: float = 1.0,
) -> np.ndarray:
    if gain != 1.0:
        samples = samples * gain
    if use_compressor:
        threshold = 0.22
        ratio = 3.0
        abs_s = np.abs(samples)
        over = np.maximum(abs_s - threshold, 0.0)
        compressed = threshold + over / ratio
        samples = np.sign(samples) * np.where(abs_s > threshold, compressed, abs_s)
    if output_gain != 1.0:
        samples = samples * output_gain
    peak = np.max(np.abs(samples)) if len(samples) else 0.0
    if peak > 0.98:
        samples = samples * (0.98 / peak)
    elif 0 < peak < 0.15:
        samples = samples * min(6.0, 0.28 / peak)
    return samples


def _enhance_numpy(path: str, settings: dict) -> None:
    samples, rate, _ = _read_wav(path)
    if settings.get("highpass_enabled", True):
        samples = _highpass(samples, rate, float(settings.get("highpass_hz", 100)))
    samples = _noise_gate(samples, rate, int(settings.get("noise_gate", 18)))
    samples = _spectral_denoise(samples, rate, int(settings.get("noise_reduction", 50)))
    samples = _reduce_echo(samples, rate, int(settings.get("echo_reduction", 45)))
    samples = _apply_gain_and_limiter(
        samples,
        float(settings.get("gain", 1.0)),
        bool(settings.get("compressor", True)),
        float(settings.get("output_gain", 1.0)),
    )
    _write_wav(path, samples, rate)


def _build_ffmpeg_filter(settings: dict) -> str:
    parts: list[str] = []
    if settings.get("highpass_enabled", True):
        hz = int(settings.get("highpass_hz", 100))
        parts.append(f"highpass=f={hz}")
    nr = int(settings.get("noise_reduction", 50))
    if nr > 0:
        nf = -10 - int(nr * 0.35)
        parts.append(f"afftdn=nf={nf}:nt=w")
    gate = int(settings.get("noise_gate", 18))
    if gate > 0:
        threshold = max(0.005, gate / 1000.0)
        parts.append(f"agate=threshold={threshold}:ratio=3:attack=5:release=250")
    echo = int(settings.get("echo_reduction", 45))
    if echo > 25:
        # Extra denoise pass — helps tame room reflection on cheap mics.
        parts.append(f"afftdn=nf={-18 - echo // 4}:nt=w")
    gain = float(settings.get("gain", 1.0))
    if gain != 1.0:
        parts.append(f"volume={gain:.2f}")
    if settings.get("compressor", True):
        parts.append("acompressor=threshold=-20dB:ratio=3:attack=5:release=120")
    out_gain = float(settings.get("output_gain", 1.0))
    if out_gain != 1.0:
        parts.append(f"volume={out_gain:.2f}")
    parts.append("alimiter=limit=0.95")
    return ",".join(parts)


def enhance_voice_wav_copy(
    src_path: str,
    dest_path: str,
    settings: dict | None = None,
    *,
    preview: bool = False,
) -> str:
    """Apply enhancement from *src_path* into *dest_path* (non-destructive preview)."""
    import shutil

    if not src_path or not os.path.exists(src_path) or os.path.getsize(src_path) <= 44:
        raise FileNotFoundError(f"Source audio not found: {src_path}")
    os.makedirs(os.path.dirname(dest_path) or ".", exist_ok=True)
    shutil.copy2(src_path, dest_path)
    cfg = normalize_voice_enhancement(settings or DEFAULT_VOICE_ENHANCEMENT)
    if not cfg.get("enabled", True):
        return dest_path
    enhance_voice_wav(dest_path, cfg, restore_from=src_path, preview=preview)
    return dest_path


def _enhance_ffmpeg(path: str, settings: dict) -> bool:
    ffmpeg = _ffmpeg_exe()
    if not ffmpeg:
        return False
    filt = _build_ffmpeg_filter(settings)
    if not filt:
        return False
    tmp = f"{path}.enhanced.wav"
    try:
        cmd = [
            ffmpeg,
            "-y",
            "-hide_banner",
            "-loglevel",
            "error",
            "-i",
            path,
            "-af",
            filt,
            "-ac",
            "1",
            "-ar",
            "44100",
            "-c:a",
            "pcm_s16le",
            tmp,
        ]
        subprocess.run(cmd, check=True, capture_output=True)
        if os.path.getsize(tmp) > 44:
            os.replace(tmp, path)
            return True
    except Exception:
        if os.path.exists(tmp):
            os.remove(tmp)
    return False


def _apply_output_gain_only(path: str, output_gain: float) -> None:
    if output_gain == 1.0:
        return
    samples, rate, _ = _read_wav(path)
    samples = _apply_gain_and_limiter(samples, 1.0, False, output_gain)
    _write_wav(path, samples, rate)


def _restore_source(path: str, restore_from: str | None = None) -> bool:
    from slide_voice import raw_audio_path

    source = restore_from or raw_audio_path(path)
    if source and os.path.exists(source) and os.path.getsize(source) > 44:
        shutil.copy2(source, path)
        return True
    return False


def enhance_voice_wav(
    path: str,
    settings: dict | None = None,
    *,
    restore_from: str | None = None,
    preview: bool = False,
) -> str:
    """Apply configured enhancement to a PCM WAV file in place."""
    if not path or not os.path.exists(path) or os.path.getsize(path) <= 44:
        return path
    from audio_convert import is_audible_wav, wav_peak_level

    _restore_source(path, restore_from)
    before_peak = wav_peak_level(path)
    cfg = normalize_voice_enhancement(settings or DEFAULT_VOICE_ENHANCEMENT)
    if cfg.get("enabled", True):
        if _enhance_ffmpeg(path, cfg):
            if (
                not preview
                and not is_audible_wav(path)
                and before_peak > 0.02
                and _restore_source(path, restore_from)
            ):
                print("VOICE_DEBUG: Enhancement too quiet — kept raw recording for playback/export")
            return path
        _enhance_numpy(path, cfg)
        if (
            not preview
            and not is_audible_wav(path)
            and before_peak > 0.02
            and _restore_source(path, restore_from)
        ):
            print("VOICE_DEBUG: Enhancement too quiet — kept raw recording for playback/export")
        return path
    _apply_output_gain_only(path, float(cfg.get("output_gain", 1.0)))
    return path


class StreamingEnhancer:
    """Low-latency chunk processor for live mic monitoring (approximates saved enhancement)."""

    def __init__(self, settings: dict | None = None):
        self._cfg = normalize_voice_enhancement(settings or DEFAULT_VOICE_ENHANCEMENT)
        self._rate = 44100
        self.reset_state()

    def reset_state(self) -> None:
        self._hp_prev_y = 0.0
        self._hp_prev_x = 0.0
        self._gate_current = 1.0
        self._delay_buf = np.zeros(max(self._rate // 2, 8000), dtype=np.float32)
        self._delay_idx = 0
        self._noise_floor = 0.002

    def set_sample_rate(self, rate: int) -> None:
        if rate > 0 and rate != self._rate:
            self._rate = rate
            self.reset_state()

    def update_settings(self, settings: dict | None) -> None:
        self._cfg = normalize_voice_enhancement(settings or DEFAULT_VOICE_ENHANCEMENT)

    def process(self, samples: np.ndarray) -> np.ndarray:
        if samples.size == 0:
            return samples
        cfg = self._cfg
        if not cfg.get("enabled", True):
            out = samples.astype(np.float32, copy=True)
            out_gain = float(cfg.get("output_gain", 1.0))
            if out_gain != 1.0:
                out *= out_gain
            return np.clip(out, -1.0, 1.0)

        s = samples.astype(np.float32, copy=False)
        if cfg.get("highpass_enabled", True):
            s = self._highpass_stream(s, float(cfg.get("highpass_hz", 100)))
        s = self._noise_gate_stream(s, int(cfg.get("noise_gate", 18)))
        s = self._light_denoise_stream(s, int(cfg.get("noise_reduction", 50)))
        s = self._echo_reduce_stream(s, int(cfg.get("echo_reduction", 45)))
        return _apply_gain_and_limiter(
            s,
            float(cfg.get("gain", 1.0)),
            bool(cfg.get("compressor", True)),
            float(cfg.get("output_gain", 1.0)),
        )

    def _highpass_stream(self, samples: np.ndarray, cutoff: float) -> np.ndarray:
        if cutoff <= 0 or samples.size < 2:
            return samples
        rate = self._rate
        rc = 1.0 / (2.0 * np.pi * cutoff)
        dt = 1.0 / rate
        alpha = rc / (rc + dt)
        out = np.empty_like(samples)
        prev_y = self._hp_prev_y
        prev_x = self._hp_prev_x
        for i, x in enumerate(samples):
            y = alpha * (prev_y + x - prev_x)
            out[i] = y
            prev_y, prev_x = y, x
        self._hp_prev_y = prev_y
        self._hp_prev_x = prev_x
        return out

    def _noise_gate_stream(self, samples: np.ndarray, threshold_pct: int) -> np.ndarray:
        if threshold_pct <= 0:
            return samples
        threshold = (threshold_pct / 100.0) * 0.35
        attack = max(1, int(self._rate * 0.004))
        release = max(1, int(self._rate * 0.12))
        out = np.empty_like(samples)
        current = self._gate_current
        for i, x in enumerate(samples):
            level = abs(float(x))
            target = 1.0 if level >= threshold else 0.0
            step = (1.0 / attack) if target < current else (1.0 / release)
            if target < current:
                current = max(target, current - step)
            else:
                current = min(target, current + step)
            out[i] = x * current
        self._gate_current = current
        return out

    def _light_denoise_stream(self, samples: np.ndarray, strength_pct: int) -> np.ndarray:
        if strength_pct <= 0:
            return samples
        strength = strength_pct / 100.0
        out = np.empty_like(samples)
        floor = self._noise_floor
        for i, x in enumerate(samples):
            mag = abs(float(x))
            if mag < 0.04:
                floor = floor * 0.995 + mag * 0.005
            cleaned = mag - floor * strength * 2.5
            if cleaned < 0.0:
                cleaned = 0.0
            out[i] = np.sign(x) * cleaned if mag > 1e-6 else 0.0
        self._noise_floor = floor
        return out

    def _echo_reduce_stream(self, samples: np.ndarray, amount_pct: int) -> np.ndarray:
        if amount_pct <= 0:
            return samples
        amount = amount_pct / 100.0
        delay = min(len(self._delay_buf) - 1, int(self._rate * (0.04 + amount * 0.12)))
        if delay <= 0:
            return samples
        buf = self._delay_buf
        idx = self._delay_idx
        out = np.empty_like(samples)
        for i, x in enumerate(samples):
            delayed = buf[(idx - delay) % len(buf)]
            buf[idx % len(buf)] = x
            idx += 1
            out[i] = x - delayed * amount * 0.55
        self._delay_idx = idx
        return out


LISTENING_TARGET_PEAK = 0.92
LISTENING_BASELINE_GAIN = 2.0
LISTENING_MAX_GAIN = 12.0
LISTENING_MAX_NORMALIZE = 8.0

VIDEO_EXPORT_TARGET_PEAK = LISTENING_TARGET_PEAK
VIDEO_EXPORT_MAX_GAIN = LISTENING_MAX_GAIN


def export_output_gain(voice_settings: dict | None = None) -> float:
    from voice_audio_settings import normalize_voice_enhancement

    cfg = normalize_voice_enhancement(voice_settings)
    return float(cfg.get("output_gain", LISTENING_BASELINE_GAIN))


def compute_listening_gain(peak: float, output_gain: float) -> float:
    """Normalize quiet clips, then apply saved/video volume relative to the default."""
    peak = max(float(peak), 1e-6)
    relative = float(output_gain) / LISTENING_BASELINE_GAIN
    normalize = min(LISTENING_MAX_NORMALIZE, LISTENING_TARGET_PEAK / peak)
    return min(LISTENING_MAX_GAIN, relative * normalize)


def compute_video_export_volume_factor(peak: float, output_gain: float) -> float:
    """Boost quiet recordings toward a target peak, then apply saved/video output gain."""
    return compute_listening_gain(peak, output_gain)


def prepare_playback_audio(source: str, voice_settings: dict | None = None) -> str:
    """Boost *source* for in-app listening using the current saved/video volume."""
    from audio_convert import wav_peak_level
    from audio_input_devices import voice_debug
    from voice_audio_settings import load_voice_enhancement

    if not source or not os.path.isfile(source) or os.path.getsize(source) <= 44:
        return source

    cfg = normalize_voice_enhancement(voice_settings or load_voice_enhancement())
    output_gain = float(cfg.get("output_gain", LISTENING_BASELINE_GAIN))
    peak = wav_peak_level(source)
    gain = compute_listening_gain(peak, output_gain)
    if abs(gain - 1.0) < 0.06:
        return source

    cache = f"{os.path.splitext(source)[0]}.play_{gain:.2f}.wav"
    src_mtime = os.path.getmtime(source)
    if os.path.isfile(cache) and os.path.getmtime(cache) >= src_mtime:
        voice_debug(f"Playback cache: {os.path.basename(cache)} (gain {gain:.2f})")
        return cache

    samples, rate, _ = _read_wav(source)
    samples = samples.astype(np.float32) * gain
    peak_after = float(np.max(np.abs(samples))) if len(samples) else 0.0
    if peak_after > 0.98:
        samples = samples * (0.98 / peak_after)
    _write_wav(cache, samples, rate)
    voice_debug(
        f"Playback boost: {os.path.basename(source)} peak={peak:.3f} gain={gain:.2f}"
    )
    return cache


def prepare_audio_clip_for_video_export(clip, audio_path: str, voice_settings: dict | None = None):
    """Apply loudness normalization and output_gain before muxing audio into video."""
    import os

    from audio_convert import wav_peak_level

    output_gain = export_output_gain(voice_settings)
    peak = wav_peak_level(audio_path) if audio_path and os.path.isfile(audio_path) else 0.0
    if peak <= 0 and hasattr(clip, "max_volume"):
        try:
            mv = clip.max_volume()
            if mv:
                peak = float(mv)
        except Exception:
            pass

    factor = compute_video_export_volume_factor(peak, output_gain)
    if abs(factor - 1.0) < 0.02:
        return clip
    print(
        f"DEBUG: Video audio boost {os.path.basename(audio_path or 'clip')}: "
        f"peak={peak:.3f} factor={factor:.2f}"
    )
    return clip.with_volume_scaled(factor)
