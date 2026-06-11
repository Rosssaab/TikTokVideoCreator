"""Record, play, and import per-slide voice audio."""

from __future__ import annotations

import os
import shutil
import time
from collections.abc import Callable

from PyQt6.QtCore import QObject, QTimer, QUrl, pyqtSignal
from PyQt6.QtMultimedia import (
    QAudioInput,
    QMediaCaptureSession,
    QMediaFormat,
    QMediaPlayer,
    QMediaRecorder,
)

from audio_convert import prepare_slide_recording
from audio_input_devices import (
    MicLevelMonitor,
    create_playback_audio_output,
    load_saved_input_device_id,
    resolve_input_device,
    save_input_device_id,
    voice_debug,
)
from slide_audio import resolve_slide_audio, slide_storage_path


def raw_audio_path(wav_path: str) -> str:
    base, ext = os.path.splitext(wav_path)
    return f"{base}.raw{ext or '.wav'}"


def _safe_remove(path: str, *, retries: int = 10, delay: float = 0.15) -> None:
    """Delete a file, retrying while another process still has it open (Windows)."""
    if not path:
        return
    last_err: OSError | None = None
    for _ in range(retries):
        if not os.path.exists(path):
            return
        try:
            os.remove(path)
            return
        except PermissionError as exc:
            last_err = exc
            time.sleep(delay)
        except OSError as exc:
            last_err = exc
            if getattr(exc, "winerror", None) != 32:
                raise
            time.sleep(delay)
    if last_err:
        raise last_err


def preserve_raw_recording(wav_path: str) -> None:
    """Keep an un-enhanced copy for speech-to-text."""
    if not wav_path or not os.path.exists(wav_path):
        return
    raw = raw_audio_path(wav_path)
    shutil.copy2(wav_path, raw)


def import_audio_file(src_path: str, dest_wav_path: str) -> None:
    os.makedirs(os.path.dirname(dest_wav_path) or ".", exist_ok=True)
    shutil.copy2(src_path, dest_wav_path)
    prepare_slide_recording(dest_wav_path)
    preserve_raw_recording(dest_wav_path)


class SlideVoiceController(QObject):
    """Play / record / import audio for one slide (group_idx + img_idx)."""

    status_changed = pyqtSignal(str)
    recording_changed = pyqtSignal(bool)
    playback_changed = pyqtSignal(bool)
    level_changed = pyqtSignal(float)
    debug_log = pyqtSignal(str)

    def __init__(self, wav_folder, parent=None):
        super().__init__(parent)
        if callable(wav_folder):
            self._wav_folder_getter: Callable[[], str] = wav_folder
        else:
            self._wav_folder_getter = lambda folder=str(wav_folder): folder
        self.group_idx: int | None = None
        self.img_idx: int | None = None
        self.input_device_id: str = load_saved_input_device_id()
        self._recording = False
        self._capture_session = None
        self._recorder = None
        self._audio_input = None
        self._player = None
        self._audio_output = None
        self._pending_play_path: str | None = None
        self._playback_armed = False
        self._level_monitor = MicLevelMonitor(self)
        self._level_monitor.level_changed.connect(self.level_changed.emit)
        self._level_monitor.debug_log.connect(self._emit_debug)
        self._monitoring_test = False
        self._file_growth_timer = QTimer(self)
        self._file_growth_timer.setInterval(200)
        self._file_growth_timer.timeout.connect(self._poll_recording_file)
        self._last_record_size = 0
        os.makedirs(self._wav_folder_getter(), exist_ok=True)

    @property
    def wav_folder(self) -> str:
        folder = self._wav_folder_getter()
        os.makedirs(folder, exist_ok=True)
        return folder

    def set_input_device_id(self, device_id: str, *, persist: bool = True) -> None:
        from audio_input_devices import normalize_device_id

        self.input_device_id = normalize_device_id(device_id)
        if persist:
            save_input_device_id(self.input_device_id)
        self._emit_debug(f"Microphone set to: {self._device_label()}")

    def _resolved_device(self):
        return resolve_input_device(self.input_device_id or None)

    def _device_label(self) -> str:
        device = self._resolved_device()
        return device.description() if not device.isNull() else "No microphone"

    def _emit_debug(self, message: str) -> None:
        voice_debug(message)
        self.debug_log.emit(message)

    def set_slide(self, group_idx: int, img_idx: int) -> None:
        if self._recording:
            self.stop_recording()
        if self._monitoring_test:
            self.stop_test_mic()
        self.release_playback()
        self.group_idx = group_idx
        self.img_idx = img_idx
        self._emit_status()

    def clear_slide(self) -> None:
        if self._recording:
            self.stop_recording()
        if self._monitoring_test:
            self.stop_test_mic()
        self.release_playback()
        self.group_idx = None
        self.img_idx = None
        self.status_changed.emit("No image selected")

    def slide_is_set(self) -> bool:
        return self.group_idx is not None and self.img_idx is not None

    def storage_path(self) -> str | None:
        if not self.slide_is_set():
            return None
        return slide_storage_path(self.wav_folder, self.group_idx, self.img_idx)

    def resolved_path(self) -> str | None:
        if not self.slide_is_set():
            return None
        return resolve_slide_audio(self.wav_folder, self.group_idx, self.img_idx)

    def has_recording(self) -> bool:
        path = self.playback_path() or self.resolved_path()
        return bool(path and os.path.getsize(path) > 0)

    def is_recording(self) -> bool:
        return self._recording

    def is_playing(self) -> bool:
        if self._player is None:
            return False
        from PyQt6.QtMultimedia import QMediaPlayer

        return self._player.playbackState() == QMediaPlayer.PlaybackState.PlayingState

    def is_testing_mic(self) -> bool:
        return self._monitoring_test

    def _notify_playback_changed(self) -> None:
        self.playback_changed.emit(self.is_playing())

    def _emit_status(self) -> None:
        if not self.slide_is_set():
            self.status_changed.emit("No image selected")
        elif self._recording:
            self.status_changed.emit("Recording...")
        elif self.has_recording():
            self.status_changed.emit("Recorded")
        else:
            self.status_changed.emit("Not recorded")

    def _ensure_player(self) -> None:
        if self._player is None:
            self._audio_output = create_playback_audio_output(self)
            self._player = QMediaPlayer(self)
            self._player.setLoops(1)
            self._player.setAudioOutput(self._audio_output)
            self._player.playbackStateChanged.connect(self._on_player_state)
            self._player.mediaStatusChanged.connect(self._on_player_media_status)
            self._player.errorOccurred.connect(self._on_player_error)

    def _start_playback_if_ready(self) -> None:
        from PyQt6.QtMultimedia import QMediaPlayer

        if not self._pending_play_path or self._player is None or self._playback_armed:
            return
        if self._player.mediaStatus() in (
            QMediaPlayer.MediaStatus.LoadedMedia,
            QMediaPlayer.MediaStatus.BufferedMedia,
        ):
            self._player.play()
            self._playback_armed = True

    def _on_player_media_status(self, status) -> None:
        from PyQt6.QtMultimedia import QMediaPlayer

        if status in (
            QMediaPlayer.MediaStatus.LoadedMedia,
            QMediaPlayer.MediaStatus.BufferedMedia,
        ):
            self._start_playback_if_ready()
        elif status == QMediaPlayer.MediaStatus.EndOfMedia:
            self._pending_play_path = None
            self._playback_armed = False
            self._emit_status()
            self._notify_playback_changed()
        elif status == QMediaPlayer.MediaStatus.InvalidMedia:
            path = self._pending_play_path or "?"
            self._pending_play_path = None
            self._playback_armed = False
            self._emit_debug(f"Cannot play audio — invalid media: {path}")
            self._notify_playback_changed()

    def _on_player_state(self, state) -> None:
        from PyQt6.QtMultimedia import QMediaPlayer

        if state == QMediaPlayer.PlaybackState.PlayingState:
            self._notify_playback_changed()
            return

        # StoppedState also fires while loading — only reset after playback actually finished.
        if state == QMediaPlayer.PlaybackState.StoppedState and self._player is not None:
            if self._player.mediaStatus() == QMediaPlayer.MediaStatus.EndOfMedia:
                self._pending_play_path = None
                self._playback_armed = False
                self._player.setSource(QUrl())
                self._emit_status()
            self._notify_playback_changed()

    def _on_player_error(self, error, message: str = "") -> None:
        from PyQt6.QtMultimedia import QMediaPlayer

        if error == QMediaPlayer.Error.NoError:
            return
        path = self._pending_play_path or "?"
        self._pending_play_path = None
        self._playback_armed = False
        self._emit_debug(f"Playback error ({error}): {message or 'unknown'} — {path}")
        self._notify_playback_changed()

    def release_playback(self) -> None:
        """Stop playback and release the WAV file so it can be deleted."""
        self._pending_play_path = None
        self._playback_armed = False
        if self._player is not None:
            self._player.stop()
            self._player.setSource(QUrl())
            # Brief pause so Windows releases the file handle after QMediaPlayer stops.
            time.sleep(0.05)
        self._notify_playback_changed()

    def playback_path(self) -> str | None:
        if not self.slide_is_set():
            return None
        from slide_audio import resolve_playback_audio

        return resolve_playback_audio(self.wav_folder, self.group_idx, self.img_idx)

    def play(self) -> bool:
        if not self.slide_is_set():
            return False
        if self._monitoring_test:
            self.stop_test_mic()
        if self._recording:
            self.stop_recording()
        path = self.playback_path()
        if not path:
            return False
        from audio_enhance import prepare_playback_audio

        play_path = prepare_playback_audio(path)
        self.release_playback()
        self._ensure_player()
        if self._audio_output is not None:
            self._audio_output.setVolume(1.0)
        abs_path = os.path.abspath(play_path)
        self._pending_play_path = abs_path
        self._player.setSource(QUrl.fromLocalFile(abs_path))
        self._start_playback_if_ready()
        label = os.path.basename(path)
        if label.endswith(".raw.wav"):
            label += " (original)"
        self._emit_debug(f"Playing {label} ({os.path.getsize(path)} bytes)")
        self._notify_playback_changed()
        return True

    def stop_playback(self) -> None:
        self.release_playback()

    def start_test_mic(self) -> bool:
        if self._recording:
            self._emit_debug("Cannot test mic while recording")
            return False
        if self._monitoring_test:
            return True
        device = self._resolved_device()
        if device.isNull():
            self._emit_debug("No microphone detected by Windows/Qt")
            return False
        if self._level_monitor.start(device):
            self._monitoring_test = True
            self._emit_debug(f"Mic test listening on: {device.description()}")
            return True
        return False

    def stop_test_mic(self) -> None:
        if not self._monitoring_test:
            return
        self._level_monitor.stop()
        self._monitoring_test = False
        self._emit_debug("Mic test stopped")

    def toggle_test_mic(self) -> bool:
        if self._monitoring_test:
            self.stop_test_mic()
            return False
        return self.start_test_mic()

    def _start_level_monitor(self) -> None:
        if self._monitoring_test:
            return
        device = self._resolved_device()
        if self._level_monitor.start(device):
            return
        self._emit_debug("Live level meter unavailable while recording — watching file size instead")
        self._last_record_size = 0
        self._file_growth_timer.start()

    def _poll_recording_file(self) -> None:
        path = self.storage_path()
        if not path or not os.path.exists(path):
            self.level_changed.emit(0.0)
            return
        size = os.path.getsize(path)
        if size > self._last_record_size:
            self.level_changed.emit(0.4)
            self._emit_debug(f"Recording file growing: {size} bytes")
        else:
            self.level_changed.emit(0.05)
        self._last_record_size = size

    def _stop_level_monitor(self) -> None:
        self._file_growth_timer.stop()
        if self._monitoring_test:
            return
        self._level_monitor.stop()

    def _on_recorder_state(self, state) -> None:
        from PyQt6.QtMultimedia import QMediaRecorder

        names = {
            QMediaRecorder.RecorderState.StoppedState: "Stopped",
            QMediaRecorder.RecorderState.RecordingState: "Recording",
            QMediaRecorder.RecorderState.PausedState: "Paused",
        }
        self._emit_debug(f"Recorder state: {names.get(state, state)}")

    def _on_recorder_error(self, _error, message: str) -> None:
        self._emit_debug(f"Recorder error: {message}")

    def start_recording(self) -> bool:
        if not self.slide_is_set() or self._recording:
            return False
        if self._monitoring_test:
            self.stop_test_mic()
        self.release_playback()
        path = self.storage_path()
        if not path:
            return False
        device = self._resolved_device()
        if device.isNull():
            self._emit_debug("Cannot record — no microphone device found")
            return False

        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        try:
            _safe_remove(path)
            raw = raw_audio_path(path)
            _safe_remove(raw)
            mp3_path = os.path.splitext(path)[0] + ".mp3"
            _safe_remove(mp3_path)
        except OSError as exc:
            self._emit_debug(
                f"Cannot start recording — audio file is still in use. "
                f"Stop playback and wait a moment, then try again. ({exc})"
            )
            return False

        self._audio_input = QAudioInput(device)
        self._recorder = QMediaRecorder()
        self._capture_session = QMediaCaptureSession()
        self._capture_session.setAudioInput(self._audio_input)
        self._capture_session.setRecorder(self._recorder)
        media_format = QMediaFormat()
        media_format.setFileFormat(QMediaFormat.FileFormat.Wave)
        media_format.setAudioCodec(QMediaFormat.AudioCodec.Wave)
        self._recorder.setMediaFormat(media_format)
        self._recorder.setOutputLocation(QUrl.fromLocalFile(os.path.abspath(path)))
        self._recorder.recorderStateChanged.connect(self._on_recorder_state)
        self._recorder.errorOccurred.connect(self._on_recorder_error)

        self._emit_debug(
            f"Recording to {os.path.abspath(path)} using {device.description()}"
        )
        self._recorder.record()
        self._recording = True
        self._start_level_monitor()
        self.recording_changed.emit(True)
        self._emit_status()
        return True

    def stop_recording(self) -> None:
        if self._recorder is not None:
            self._recorder.stop()
        self._recording = False
        self._stop_level_monitor()
        path = self.storage_path()
        if path and os.path.exists(path):
            size = os.path.getsize(path)
            self._emit_debug(f"Recording stopped — file size {size} bytes")
            if size > 0:
                try:
                    _, trim_start, trim_end = prepare_slide_recording(path)
                    preserve_raw_recording(path)
                    trim_note = ""
                    if trim_start > 0.05 or trim_end > 0.05:
                        trim_note = f", trimmed {trim_start:.2f}s start / {trim_end:.2f}s end"
                    self._emit_debug(
                        f"Saved WAV: {os.path.getsize(path)} bytes (raw copy kept for transcription{trim_note})"
                    )
                except Exception as exc:
                    self._emit_debug(f"Could not normalize recording: {exc}")
            else:
                self._emit_debug("Warning: recording file is empty — check mic permissions/device")
        else:
            self._emit_debug("Warning: no recording file was created")
        self.recording_changed.emit(False)
        self._emit_status()

    def toggle_recording(self) -> None:
        if self._recording:
            self.stop_recording()
        else:
            self.start_recording()

    def import_file(self, src_path: str) -> bool:
        if not self.slide_is_set() or not src_path:
            return False
        dest = self.storage_path()
        if not dest:
            return False
        import_audio_file(src_path, dest)
        self._emit_debug(f"Imported audio from {src_path}")
        self._emit_status()
        return True

    def delete_recording(self) -> bool:
        if not self.slide_is_set():
            return False
        if self._recording:
            self.stop_recording()
        self.release_playback()
        path = self.storage_path()
        try:
            if path:
                _safe_remove(path)
            raw = raw_audio_path(path or "")
            if raw:
                _safe_remove(raw)
            mp3_path = os.path.splitext(path or "")[0] + ".mp3"
            if mp3_path:
                _safe_remove(mp3_path)
        except PermissionError as exc:
            self._emit_debug(f"Could not delete recording — stop playback first: {exc}")
            return False
        except OSError as exc:
            self._emit_debug(f"Could not delete recording: {exc}")
            return False
        self._emit_debug("Recording cleared")
        self._emit_status()
        return True

    def shutdown(self) -> None:
        self.stop_test_mic()
        self.stop_recording()
        self.stop_playback()
