"""Microphone device selection and live input level monitoring."""

from __future__ import annotations

import json
import os

import numpy as np

from PyQt6.QtCore import QObject, QIODevice, QTimer, pyqtSignal
from PyQt6.QtMultimedia import (
    QAudioDevice,
    QAudioFormat,
    QAudioOutput,
    QAudioSource,
    QMediaDevices,
)

SETTINGS_PATH = os.path.join(os.path.dirname(__file__), "app_settings.json")
VOICE_DEBUG = True


def voice_debug(message: str) -> None:
    if VOICE_DEBUG:
        print(f"VOICE_DEBUG: {message}")


def normalize_device_id(value) -> str:
    """Coerce Qt/user settings values to a stable microphone id string."""
    if value is None:
        return ""
    if hasattr(value, "data"):
        return bytes(value.data()).decode("utf-8", errors="replace")
    if isinstance(value, (bytes, bytearray)):
        return value.decode("utf-8", errors="replace")
    return str(value).strip()


def device_id_str(device: QAudioDevice) -> str:
    return normalize_device_id(device.id())


def list_input_devices() -> list[tuple[str, str]]:
    """Return (device_id, description) for each audio input."""
    devices: list[tuple[str, str]] = []
    for device in QMediaDevices.audioInputs():
        desc = (device.description() or "Unknown microphone").strip()
        devices.append((device_id_str(device), desc))
    return devices


def default_input_device() -> QAudioDevice:
    return QMediaDevices.defaultAudioInput()


def _looks_like_microphone_output(description: str) -> bool:
    text = (description or "").lower()
    return "microphone" in text or " mic" in text or text.endswith(" mic")


def resolve_playback_output_device() -> QAudioDevice:
    """
    Pick speakers/headphones for playback.

    Windows often sets a USB microphone as the default output device, which is
    input-only — route playback to real speakers instead.
    """
    default = QMediaDevices.defaultAudioOutput()
    outputs = list(QMediaDevices.audioOutputs())
    if default.isNull() and outputs:
        default = outputs[0]

    if not default.isNull() and not _looks_like_microphone_output(default.description()):
        voice_debug(f"Playback output: {default.description()}")
        return default

    for device in outputs:
        desc = device.description() or ""
        if _looks_like_microphone_output(desc):
            continue
        voice_debug(f"Playback output (avoiding mic): {desc}")
        return device

    if not default.isNull():
        voice_debug(f"Playback output (fallback): {default.description()}")
        return default
    voice_debug("No audio output device found")
    return QAudioDevice()


def create_playback_audio_output(parent=None) -> QAudioOutput:
    device = resolve_playback_output_device()
    if device.isNull():
        output = QAudioOutput(parent)
    else:
        output = QAudioOutput(device, parent)
    output.setVolume(1.0)
    return output


def resolve_input_device(device_id: str | None) -> QAudioDevice:
    """Resolve saved id, or return the system default input."""
    device_id = normalize_device_id(device_id)
    if device_id:
        for device in QMediaDevices.audioInputs():
            if device_id_str(device) == device_id:
                voice_debug(f"Using microphone: {device.description()} ({device_id})")
                return device
        voice_debug(f"Saved microphone id not found, using system default: {device_id!r}")
    device = default_input_device()
    voice_debug(f"Using system default microphone: {device.description()}")
    return device


def load_saved_input_device_id() -> str:
    if not os.path.exists(SETTINGS_PATH):
        return ""
    try:
        with open(SETTINGS_PATH, encoding="utf-8") as f:
            data = json.load(f)
        voice = data.get("app_settings", {}).get("voice_recording", {})
        return normalize_device_id(voice.get("input_device_id") or "")
    except Exception as exc:
        voice_debug(f"Could not load mic setting: {exc}")
        return ""


def save_input_device_id(device_id: str) -> None:
    data: dict = {}
    if os.path.exists(SETTINGS_PATH):
        try:
            with open(SETTINGS_PATH, encoding="utf-8") as f:
                data = json.load(f)
        except Exception:
            data = {}
    app_settings = data.setdefault("app_settings", {})
    voice = app_settings.setdefault("voice_recording", {})
    voice["input_device_id"] = normalize_device_id(device_id)
    with open(SETTINGS_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    voice_debug(f"Saved microphone id: {device_id or '(system default)'}")


def _float_sample_format():
    return getattr(QAudioFormat.SampleFormat, "Float", None)


def _sample_format_name(sample_format: QAudioFormat.SampleFormat) -> str:
    names = {
        QAudioFormat.SampleFormat.UInt8: "UInt8",
        QAudioFormat.SampleFormat.Int16: "Int16",
        QAudioFormat.SampleFormat.Int32: "Int32",
    }
    float_fmt = _float_sample_format()
    if float_fmt is not None:
        names[float_fmt] = "Float"
    return names.get(sample_format, "Unknown")


def _pcm_peak_level(data: bytes, sample_format: QAudioFormat) -> float:
    """Return peak level 0.0–1.0 from a PCM chunk."""
    if not data:
        return 0.0

    fmt = sample_format.sampleFormat()
    width = sample_format.bytesPerSample()
    if width <= 0:
        return 0.0

    float_fmt = _float_sample_format()
    if float_fmt is not None and fmt == float_fmt:
        count = len(data) // 4
        if count <= 0:
            return 0.0
        samples = np.frombuffer(data[: count * 4], dtype=np.float32)
        peak = float(np.max(np.abs(samples))) if samples.size else 0.0
        return min(1.0, peak)

    if fmt == QAudioFormat.SampleFormat.Int16:
        count = len(data) // 2
        if count <= 0:
            return 0.0
        samples = np.frombuffer(data[: count * 2], dtype=np.int16)
        peak = float(np.max(np.abs(samples))) if samples.size else 0.0
        return min(1.0, peak / 32768.0)

    if fmt == QAudioFormat.SampleFormat.Int32:
        count = len(data) // 4
        if count <= 0:
            return 0.0
        samples = np.frombuffer(data[: count * 4], dtype=np.int32)
        peak = float(np.max(np.abs(samples))) if samples.size else 0.0
        return min(1.0, peak / 2147483648.0)

    if fmt == QAudioFormat.SampleFormat.UInt8:
        samples = np.frombuffer(data, dtype=np.uint8)
        if samples.size == 0:
            return 0.0
        peak = float(np.max(np.abs(samples.astype(np.int16) - 128)))
        return min(1.0, peak / 128.0)

    # Last resort: interpret using the declared sample width.
    if width == 4:
        count = len(data) // 4
        if count <= 0:
            return 0.0
        samples = np.frombuffer(data[: count * 4], dtype=np.float32)
        peak = float(np.max(np.abs(samples))) if samples.size else 0.0
        return min(1.0, peak)
    if width == 2:
        count = len(data) // 2
        if count <= 0:
            return 0.0
        samples = np.frombuffer(data[: count * 2], dtype=np.int16)
        peak = float(np.max(np.abs(samples))) if samples.size else 0.0
        return min(1.0, peak / 32768.0)
    return 0.0


def _level_monitor_format(device: QAudioDevice) -> QAudioFormat:
    """Prefer 16-bit PCM for a reliable level meter reading."""
    preferred = device.preferredFormat()
    rates = [preferred.sampleRate(), 48000, 44100]
    channels = [1, preferred.channelCount(), 2]
    seen: set[tuple[int, int]] = set()
    for rate in rates:
        if rate <= 0:
            continue
        for ch in channels:
            if ch <= 0 or (rate, ch) in seen:
                continue
            seen.add((rate, ch))
            fmt = QAudioFormat()
            fmt.setSampleRate(rate)
            fmt.setChannelCount(ch)
            fmt.setSampleFormat(QAudioFormat.SampleFormat.Int16)
            if device.isFormatSupported(fmt):
                return fmt
    return preferred


class MicLevelMonitor(QObject):
    """Read microphone PCM and emit peak levels (0.0–1.0)."""

    level_changed = pyqtSignal(float)
    debug_log = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._source: QAudioSource | None = None
        self._io: QIODevice | None = None
        self._format = QAudioFormat()
        self._timer = QTimer(self)
        self._timer.setInterval(50)
        self._timer.timeout.connect(self._poll)
        self._silent_ticks = 0
        self._display_level = 0.0

    def is_active(self) -> bool:
        return self._timer.isActive()

    def start(self, device: QAudioDevice) -> bool:
        self.stop()
        if device.isNull():
            self.debug_log.emit("No microphone device available")
            return False
        self._format = _level_monitor_format(device)
        self._display_level = 0.0
        self.debug_log.emit(
            f"Level monitor: {device.description()} "
            f"({self._format.sampleRate()} Hz, {self._format.channelCount()} ch, "
            f"{_sample_format_name(self._format.sampleFormat())})"
        )
        try:
            self._source = QAudioSource(device, self._format, self)
            self._io = self._source.start()
            if self._io is None:
                self.debug_log.emit("Level monitor: could not open microphone stream")
                self.stop()
                return False
            self._silent_ticks = 0
            self._timer.start()
            return True
        except Exception as exc:
            self.debug_log.emit(f"Level monitor failed: {exc}")
            self.stop()
            return False

    def _poll(self) -> None:
        if self._io is None:
            self.level_changed.emit(0.0)
            return
        try:
            nbytes = self._io.bytesAvailable()
            if nbytes <= 0:
                self._silent_ticks += 1
                if self._silent_ticks > 40:
                    self.level_changed.emit(0.0)
                return
            chunk = bytes(self._io.read(min(nbytes, 16384)))
            peak = _pcm_peak_level(chunk, self._format)
            if peak > self._display_level:
                self._display_level = peak
            else:
                self._display_level = (self._display_level * 0.82) + (peak * 0.18)
            if self._display_level > 0.02:
                self._silent_ticks = 0
            else:
                self._silent_ticks += 1
            self.level_changed.emit(self._display_level)
        except Exception as exc:
            self.debug_log.emit(f"Level monitor read error: {exc}")

    def stop(self) -> None:
        was_active = self._timer.isActive()
        self._timer.stop()
        if self._source is not None:
            self._source.stop()
            self._source.deleteLater()
            self._source = None
        self._io = None
        self._display_level = 0.0
        self._silent_ticks = 0
        if was_active:
            self.level_changed.emit(0.0)
