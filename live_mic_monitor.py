"""Live microphone listen-through with enhancement preview (Settings tab)."""

from __future__ import annotations

import numpy as np

from PyQt6.QtCore import QObject, QTimer, pyqtSignal
from PyQt6.QtMultimedia import QAudioFormat, QAudioSink, QAudioSource, QMediaDevices

from audio_enhance import StreamingEnhancer
from audio_input_devices import (
    _level_monitor_format,
    load_saved_input_device_id,
    resolve_input_device,
    voice_debug,
)


class LiveMicEnhanceMonitor(QObject):
    """Stream mic input through enhancement and play to the default output device."""

    status_changed = pyqtSignal(str)
    active_changed = pyqtSignal(bool)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._enhancer = StreamingEnhancer()
        self._monitor_volume = 1.0
        self._source: QAudioSource | None = None
        self._sink: QAudioSink | None = None
        self._in_io = None
        self._out_io = None
        self._format = QAudioFormat()
        self._channels = 1
        self._timer = QTimer(self)
        self._timer.setInterval(10)
        self._timer.timeout.connect(self._pump)

    def is_active(self) -> bool:
        return self._timer.isActive()

    def set_settings(self, settings: dict) -> None:
        self._enhancer.update_settings(settings)

    def set_monitor_volume(self, volume: float) -> None:
        self._monitor_volume = max(0.0, min(2.0, float(volume)))

    def start(self, settings: dict | None = None) -> bool:
        self.stop()
        if settings is not None:
            self._enhancer.update_settings(settings)
        self._enhancer.reset_state()

        device = resolve_input_device(load_saved_input_device_id() or None)
        if device.isNull():
            self.status_changed.emit("No microphone found — choose one on the Video Editor tab")
            return False

        output = QMediaDevices.defaultAudioOutput()
        if output.isNull():
            self.status_changed.emit("No audio output device found")
            return False

        self._format = _level_monitor_format(device)
        self._channels = max(1, self._format.channelCount())
        self._enhancer.set_sample_rate(self._format.sampleRate())

        try:
            self._source = QAudioSource(device, self._format, self)
            self._sink = QAudioSink(output, self._format, self)
            self._in_io = self._source.start()
            self._out_io = self._sink.start()
            if self._in_io is None or self._out_io is None:
                self.stop()
                self.status_changed.emit("Could not open microphone or speakers")
                return False
        except Exception as exc:
            self.stop()
            self.status_changed.emit(f"Live preview failed: {exc}")
            return False

        self._timer.start()
        self.active_changed.emit(True)
        self.status_changed.emit(
            f"Listening on {device.description()} — speak and adjust sliders. "
            "Use headphones to avoid feedback."
        )
        voice_debug(f"Live mic preview started: {device.description()}")
        return True

    def stop(self) -> None:
        was_active = self.is_active()
        self._timer.stop()
        if self._source is not None:
            self._source.stop()
            self._source.deleteLater()
            self._source = None
        if self._sink is not None:
            self._sink.stop()
            self._sink.deleteLater()
            self._sink = None
        self._in_io = None
        self._out_io = None
        if was_active:
            self.active_changed.emit(False)
            voice_debug("Live mic preview stopped")

    def _bytes_to_mono_float(self, data: bytes) -> np.ndarray:
        width = self._format.bytesPerSample()
        if width != 2 or not data:
            return np.array([], dtype=np.float32)
        samples = np.frombuffer(data, dtype=np.int16).astype(np.float32) / 32768.0
        if self._channels > 1:
            count = len(samples) // self._channels
            if count <= 0:
                return np.array([], dtype=np.float32)
            samples = samples[: count * self._channels].reshape(count, self._channels).mean(axis=1)
        return samples

    def _mono_float_to_bytes(self, samples: np.ndarray) -> bytes:
        clipped = np.clip(samples * self._monitor_volume, -1.0, 1.0)
        pcm = (clipped * 32767.0).astype(np.int16)
        if self._channels > 1:
            stereo = np.column_stack([pcm, pcm]).reshape(-1)
            return stereo.tobytes()
        return pcm.tobytes()

    def _output_bytes_free(self) -> int:
        if self._sink is not None:
            return int(self._sink.bytesFree())
        return 0

    def _pump(self) -> None:
        if self._in_io is None or self._out_io is None or self._sink is None:
            return
        try:
            if self._output_bytes_free() < 512:
                return
            nbytes = self._in_io.bytesAvailable()
            if nbytes < self._format.bytesPerSample():
                return
            chunk = bytes(self._in_io.read(min(nbytes, 8192)))
            samples = self._bytes_to_mono_float(chunk)
            if samples.size == 0:
                return
            processed = self._enhancer.process(samples)
            out = self._mono_float_to_bytes(processed)
            free = self._output_bytes_free()
            if free > 0:
                self._out_io.write(out[:free])
        except Exception as exc:
            voice_debug(f"Live mic preview error: {exc}")
            self.stop()
            self.status_changed.emit(f"Live preview stopped: {exc}")
