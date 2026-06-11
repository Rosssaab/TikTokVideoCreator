"""Compact voice controls for one image slide."""

from __future__ import annotations

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QWidget,
    QHBoxLayout,
    QVBoxLayout,
    QLabel,
    QPushButton,
    QMessageBox,
    QComboBox,
    QProgressBar,
)

from audio_input_devices import (
    list_input_devices,
    load_saved_input_device_id,
    normalize_device_id,
    resolve_input_device,
)
from slide_voice import SlideVoiceController

_BTN_BASE = """
    QPushButton {{
        background-color: {bg};
        color: {fg};
        border: none;
        padding: 6px 10px;
        border-radius: 4px;
        font-weight: bold;
        font-size: 11px;
        min-height: 26px;
    }}
    QPushButton:hover {{
        background-color: {hover};
    }}
    QPushButton:disabled {{
        background-color: #bdbdbd;
        color: #f5f5f5;
    }}
"""


def _style_voice_btn(btn: QPushButton, bg: str, hover: str, fg: str = "white") -> None:
    btn.setStyleSheet(_BTN_BASE.format(bg=bg, hover=hover, fg=fg))
    btn.setMinimumHeight(28)


class ImageVoicePanel(QWidget):
    """Record, play, transcribe, and preview voice for the selected image."""

    recording_started = pyqtSignal()
    recording_finished = pyqtSignal()
    audio_replaced = pyqtSignal()
    recording_cleared = pyqtSignal()
    preview_with_voice_requested = pyqtSignal()
    preview_stop_requested = pyqtSignal()
    transcribe_requested = pyqtSignal()

    def __init__(self, wav_folder, parent=None):
        super().__init__(parent)
        self.controller = SlideVoiceController(wav_folder, self)
        self._transcribing = False
        self._caption_ready = False
        self._keep_caption_on_replace = False
        self._record_replace_mode: str | None = None
        self._voice_preview_active = False
        self._build_ui()
        self._populate_mic_combo()
        self.controller.status_changed.connect(self._on_status)
        self.controller.recording_changed.connect(self._on_recording_changed)
        self.controller.playback_changed.connect(self._on_playback_changed)
        self.controller.level_changed.connect(self._on_level_changed)
        self.controller.debug_log.connect(self._on_debug_log)
        self._on_status("No image selected")

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 4, 0, 0)
        layout.setSpacing(4)

        title = QLabel("Voice for this image")
        title.setStyleSheet("font-weight: bold; font-size: 12px; color: #333;")
        layout.addWidget(title)

        mic_row = QHBoxLayout()
        mic_row.setSpacing(4)
        mic_label = QLabel("Microphone:")
        mic_label.setStyleSheet("font-size: 11px; color: #444;")
        mic_row.addWidget(mic_label)
        self.mic_combo = QComboBox()
        self.mic_combo.setMinimumWidth(200)
        self.mic_combo.setToolTip("Choose which microphone to record from")
        self.mic_combo.activated.connect(self._on_mic_activated)
        mic_row.addWidget(self.mic_combo, 1)
        self.refresh_mics_btn = QPushButton("Refresh")
        self.refresh_mics_btn.setToolTip("Re-scan microphones plugged into this PC")
        self.refresh_mics_btn.clicked.connect(self._refresh_mic_list)
        _style_voice_btn(self.refresh_mics_btn, "#607D8B", "#455A64")
        mic_row.addWidget(self.refresh_mics_btn)
        self.test_mic_btn = QPushButton("Test mic")
        self.test_mic_btn.setToolTip(
            "Listen to the selected microphone and watch the input level meter"
        )
        self.test_mic_btn.clicked.connect(self._toggle_test_mic)
        _style_voice_btn(self.test_mic_btn, "#546E7A", "#37474F")
        mic_row.addWidget(self.test_mic_btn)
        layout.addLayout(mic_row)

        self.active_mic_label = QLabel("")
        self.active_mic_label.setStyleSheet("color: #2e7d32; font-size: 10px; font-weight: bold;")
        self.active_mic_label.setWordWrap(True)
        layout.addWidget(self.active_mic_label)

        level_row = QHBoxLayout()
        level_row.setSpacing(4)
        level_caption = QLabel("Input level:")
        level_caption.setStyleSheet("font-size: 11px; color: #444;")
        level_row.addWidget(level_caption)
        self.level_bar = QProgressBar()
        self.level_bar.setRange(0, 100)
        self.level_bar.setValue(0)
        self.level_bar.setTextVisible(True)
        self.level_bar.setFormat("%p%")
        self.level_bar.setFixedHeight(16)
        self.level_bar.setToolTip("Microphone input level while testing or recording")
        self.level_bar.setStyleSheet(
            "QProgressBar { border: 1px solid #bbb; border-radius: 3px; background: #f0f0f0; }"
            "QProgressBar::chunk { background-color: #4CAF50; border-radius: 2px; }"
        )
        level_row.addWidget(self.level_bar, 1)
        self.level_hint = QLabel("Silent")
        self.level_hint.setStyleSheet("font-size: 10px; color: #888; min-width: 72px;")
        level_row.addWidget(self.level_hint)
        layout.addLayout(level_row)

        self.debug_label = QLabel("")
        self.debug_label.setWordWrap(True)
        self.debug_label.setStyleSheet("color: #666; font-size: 10px;")
        self.debug_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        layout.addWidget(self.debug_label)

        self.status_label = QLabel("Not recorded")
        self.status_label.setStyleSheet(
            "color: #333; font-size: 11px; font-weight: bold; padding: 2px 0;"
        )
        layout.addWidget(self.status_label)

        row1 = QHBoxLayout()
        row1.setSpacing(6)
        self.play_btn = QPushButton("Play")
        self.play_btn.setToolTip("Play the recording for this image")
        self.play_btn.clicked.connect(self._play)
        _style_voice_btn(self.play_btn, "#2196F3", "#1976D2")
        self._play_btn_idle_style = self.play_btn.styleSheet()
        row1.addWidget(self.play_btn)
        self.record_btn = QPushButton("Record")
        self.record_btn.setToolTip("Record your voice for this image")
        self.record_btn.clicked.connect(self._toggle_record)
        _style_voice_btn(self.record_btn, "#E53935", "#C62828")
        self._record_btn_idle_style = self.record_btn.styleSheet()
        row1.addWidget(self.record_btn)
        self.clear_btn = QPushButton("Clear")
        self.clear_btn.setToolTip("Delete the recording and caption for this image")
        self.clear_btn.clicked.connect(self._clear)
        _style_voice_btn(self.clear_btn, "#757575", "#616161")
        row1.addWidget(self.clear_btn)
        layout.addLayout(row1)

        row2 = QHBoxLayout()
        row2.setSpacing(6)
        self.transcribe_btn = QPushButton("Create text from voice")
        self.transcribe_btn.setToolTip(
            "Turn the recording into caption text using speech-to-text"
        )
        self.transcribe_btn.clicked.connect(self._on_transcribe_clicked)
        _style_voice_btn(self.transcribe_btn, "#00897B", "#00695C")
        self._transcribe_btn_idle_style = self.transcribe_btn.styleSheet()
        row2.addWidget(self.transcribe_btn, 1)
        self.preview_voice_btn = QPushButton("Preview with voice")
        self.preview_voice_btn.setToolTip(
            "Play the recording in the preview pane with captions highlighting"
        )
        self.preview_voice_btn.clicked.connect(self._on_preview_clicked)
        _style_voice_btn(self.preview_voice_btn, "#5C6BC0", "#3949AB")
        row2.addWidget(self.preview_voice_btn, 1)
        layout.addLayout(row2)

        self.record_hint = QLabel(
            "1) Record  2) Wait for caption text  3) Preview with voice"
        )
        self.record_hint.setStyleSheet("color: #888; font-size: 10px;")
        layout.addWidget(self.record_hint)

    def is_busy(self) -> bool:
        return (
            self.controller.is_recording()
            or self.controller.is_playing()
            or self.controller.is_testing_mic()
            or self._transcribing
        )

    def set_transcribing(self, active: bool) -> None:
        self._transcribing = active
        self._sync_buttons()

    def set_caption_ready(self, ready: bool) -> None:
        self._caption_ready = ready
        self._sync_buttons()

    def set_keep_caption_on_replace(self, enabled: bool) -> None:
        """When True, UI hints that re-recording can keep existing caption text."""
        self._keep_caption_on_replace = enabled
        self._update_record_button()
        self._sync_buttons()

    @property
    def record_replace_mode(self) -> str | None:
        """'keep_text', 'replace_text', or None for a first recording on this image."""
        return self._record_replace_mode

    def _on_transcribe_clicked(self) -> None:
        if self.is_busy():
            return
        self.transcribe_requested.emit()

    def set_voice_preview_active(self, active: bool) -> None:
        self._voice_preview_active = bool(active)
        self.preview_voice_btn.setText(
            "Stop preview" if self._voice_preview_active else "Preview with voice"
        )
        self._sync_buttons()

    def _on_preview_clicked(self) -> None:
        if self._voice_preview_active:
            self.preview_stop_requested.emit()
            return
        if self.is_busy():
            return
        if not self._caption_ready:
            QMessageBox.information(
                self,
                "Preview",
                "Record voice first, then wait for “Create text from voice” to finish.",
            )
            return
        self.preview_with_voice_requested.emit()

    def _selected_device_id(self) -> str:
        return normalize_device_id(self.mic_combo.currentData(Qt.ItemDataRole.UserRole))

    def _update_active_mic_label(self) -> None:
        device = resolve_input_device(self._selected_device_id() or None)
        if device.isNull():
            self.active_mic_label.setText("Active mic: none detected")
            self.active_mic_label.setStyleSheet("color: #c62828; font-size: 10px; font-weight: bold;")
            return
        choice = self.mic_combo.currentText()
        self.active_mic_label.setText(f"Active mic: {device.description()} ({choice})")
        self.active_mic_label.setStyleSheet("color: #2e7d32; font-size: 10px; font-weight: bold;")

    def _populate_mic_combo(self, keep_selection: bool = True) -> None:
        current_id = self._selected_device_id() if keep_selection and self.mic_combo.count() else ""
        if not current_id:
            current_id = load_saved_input_device_id()

        self.mic_combo.blockSignals(True)
        self.mic_combo.clear()
        default_device = resolve_input_device(None)
        default_label = (
            f"System default ({default_device.description()})"
            if not default_device.isNull()
            else "System default"
        )
        self.mic_combo.addItem(default_label, "")
        select_index = 0
        for index, (device_id, description) in enumerate(list_input_devices(), start=1):
            self.mic_combo.addItem(description, device_id)
            if device_id == current_id:
                select_index = index
        self.mic_combo.setCurrentIndex(select_index)
        self.mic_combo.blockSignals(False)

        device_id = self._selected_device_id()
        self.controller.set_input_device_id(device_id, persist=False)
        self._update_active_mic_label()

    def _refresh_mic_list(self) -> None:
        if self.is_busy():
            return
        self._populate_mic_combo(keep_selection=True)
        self.controller.debug_log.emit("Microphone list refreshed")

    def _on_mic_activated(self, _index: int) -> None:
        if self.controller.is_recording():
            return
        device_id = self._selected_device_id()
        self.controller.set_input_device_id(device_id)
        self._update_active_mic_label()
        if self.controller.is_testing_mic():
            self.controller.stop_test_mic()
            self.controller.start_test_mic()
        self.test_mic_btn.setText("Stop test" if self.controller.is_testing_mic() else "Test mic")

    def _on_level_changed(self, level: float) -> None:
        pct = int(min(100, max(0, round(level * 100))))
        self.level_bar.setValue(pct)
        if pct >= 8:
            self.level_hint.setText("Hearing audio")
            self.level_hint.setStyleSheet("font-size: 10px; color: #2e7d32; min-width: 72px;")
        elif pct >= 2:
            self.level_hint.setText("Quiet")
            self.level_hint.setStyleSheet("font-size: 10px; color: #f57c00; min-width: 72px;")
        else:
            self.level_hint.setText("Silent")
            self.level_hint.setStyleSheet("font-size: 10px; color: #888; min-width: 72px;")

    def _on_debug_log(self, message: str) -> None:
        self.debug_label.setText(message)

    def set_slide(self, group_idx: int, img_idx: int) -> None:
        self.controller.set_slide(group_idx, img_idx)
        self._populate_mic_combo(keep_selection=True)
        self._transcribing = False
        self._sync_buttons()

    def clear_slide(self) -> None:
        self.controller.clear_slide()
        self._transcribing = False
        self._caption_ready = False
        self._sync_buttons()
        self.mic_combo.setEnabled(False)
        self._on_level_changed(0.0)

    def refresh(self) -> None:
        self.controller._emit_status()

    def shutdown(self) -> None:
        self.controller.shutdown()

    def _on_status(self, text: str) -> None:
        self.status_label.setText(text)
        self._sync_buttons()

    def _update_record_button(self) -> None:
        recording = self.controller.is_recording()
        if recording:
            self.record_btn.setText("Stop recording")
            self.record_btn.setToolTip("Stop and save this recording")
            _style_voice_btn(self.record_btn, "#D84315", "#BF360C")
            self.record_hint.setText("Recording… click Stop recording when you are done.")
            self.record_hint.setStyleSheet("color: #c62828; font-size: 10px; font-weight: bold;")
        else:
            self.record_btn.setText("Record")
            if self._keep_caption_on_replace:
                self.record_btn.setToolTip(
                    "Record a new take — you will be asked to confirm before overwriting"
                )
            else:
                self.record_btn.setToolTip(
                    "Record your voice for this image"
                )
            self.record_btn.setStyleSheet(self._record_btn_idle_style)
            if self._transcribing:
                self.record_hint.setText("Creating caption text from your recording…")
                self.record_hint.setStyleSheet("color: #00695C; font-size: 10px; font-weight: bold;")
            elif self._keep_caption_on_replace:
                self.record_hint.setText(
                    "Caption is set — Record replaces audio only (you will be asked to confirm)."
                )
                self.record_hint.setStyleSheet("color: #5C6BC0; font-size: 10px;")
            else:
                self.record_hint.setText(
                    "1) Record  2) Wait for caption text  3) Preview with voice"
                )
                self.record_hint.setStyleSheet("color: #888; font-size: 10px;")

    def _update_transcribe_button(self) -> None:
        if self._transcribing:
            self.transcribe_btn.setText("Creating text…")
            self.transcribe_btn.setToolTip("Speech-to-text in progress — please wait")
            _style_voice_btn(self.transcribe_btn, "#004D40", "#00352C")
        else:
            self.transcribe_btn.setText("Create text from voice")
            self.transcribe_btn.setToolTip(
                "Turn the recording into caption text using speech-to-text"
            )
            self.transcribe_btn.setStyleSheet(self._transcribe_btn_idle_style)

    def _on_recording_changed(self, recording: bool) -> None:
        if recording:
            self.recording_started.emit()
        self._update_record_button()
        self._sync_buttons()
        if not recording:
            self._on_level_changed(0.0)
            if self.controller.has_recording():
                self.recording_finished.emit()
            self._record_replace_mode = None

    def _update_play_button(self, playing: bool | None = None) -> None:
        if playing is None:
            playing = self.controller.is_playing()
        if playing:
            self.play_btn.setText("Stop Play")
            self.play_btn.setToolTip("Stop playback of this image's recording")
            _style_voice_btn(self.play_btn, "#1565C0", "#0D47A1")
        else:
            self.play_btn.setText("Play")
            self.play_btn.setToolTip("Play the recording for this image")
            self.play_btn.setStyleSheet(self._play_btn_idle_style)

    def _on_playback_changed(self, playing: bool) -> None:
        self._update_play_button(playing)
        self._sync_buttons()

    def _sync_buttons(self) -> None:
        slide_ok = self.controller.slide_is_set()
        recording = self.controller.is_recording()
        playing = self.controller.is_playing()
        testing = self.controller.is_testing_mic()
        busy = self.is_busy()
        has_audio = self.controller.has_recording()

        self._update_record_button()
        self._update_transcribe_button()
        self._update_play_button(playing)

        if self._voice_preview_active:
            for btn in (
                self.record_btn,
                self.play_btn,
                self.test_mic_btn,
                self.transcribe_btn,
                self.clear_btn,
            ):
                btn.setEnabled(False)
            self.mic_combo.setEnabled(False)
            self.refresh_mics_btn.setEnabled(False)
            self.preview_voice_btn.setEnabled(True)
            return

        self.record_btn.setEnabled(slide_ok and not playing and not self._transcribing and not testing)
        self.play_btn.setEnabled(slide_ok and has_audio and not recording and not self._transcribing and not testing)
        self.test_mic_btn.setEnabled(slide_ok and (testing or not busy))
        self.mic_combo.setEnabled(slide_ok and not busy)
        self.refresh_mics_btn.setEnabled(slide_ok and not busy)
        self.clear_btn.setEnabled(slide_ok and has_audio and not busy)

        self.transcribe_btn.setEnabled(slide_ok and has_audio and not recording and not playing and not testing)
        self.preview_voice_btn.setEnabled(
            slide_ok
            and has_audio
            and self._caption_ready
            and not busy
        )

    def _toggle_test_mic(self) -> None:
        if self.is_busy() and not self.controller.is_testing_mic():
            return
        if self.controller.toggle_test_mic():
            self.test_mic_btn.setText("Stop test")
            self.test_mic_btn.setToolTip("Stop the microphone test")
        else:
            self.test_mic_btn.setText("Test mic")
            self.test_mic_btn.setToolTip(
                "Listen to the selected microphone and watch the input level meter"
            )
            self._on_level_changed(0.0)
        self._sync_buttons()

    def _play(self) -> None:
        if self._transcribing:
            return
        if self.controller.is_playing():
            self.controller.stop_playback()
            return
        parent = self.parentWidget()
        if parent is not None and hasattr(parent, "release_slide_audio_locks"):
            if self.controller.slide_is_set():
                parent.release_slide_audio_locks(self.controller.img_idx)
        if not self.controller.play():
            QMessageBox.information(self, "Play", "No recording for this image yet.")

    def _release_slide_audio_locks(self) -> None:
        self.controller.release_playback()
        parent = self.parentWidget()
        while parent is not None:
            if hasattr(parent, "release_slide_audio_locks"):
                if self.controller.slide_is_set():
                    parent.release_slide_audio_locks(self.controller.img_idx)
                break
            parent = parent.parentWidget()

    def _confirm_overwrite_recording(self) -> str | None:
        """Return 'replace_text', 'keep_text', or None when cancelled."""
        msg = QMessageBox(self)
        msg.setWindowTitle("Replace recording?")
        msg.setText("This image already has a recording.")
        msg.setInformativeText(
            "Replace Text — new audio and new caption from speech-to-text.\n"
            "Keep Text — new audio only; your current caption stays as-is."
        )
        msg.setIcon(QMessageBox.Icon.Question)

        replace_btn = msg.addButton("Replace Text", QMessageBox.ButtonRole.DestructiveRole)
        keep_btn = msg.addButton("Keep Text", QMessageBox.ButtonRole.AcceptRole)
        cancel_btn = msg.addButton("Cancel", QMessageBox.ButtonRole.RejectRole)
        msg.setDefaultButton(keep_btn)

        msg.setStyleSheet("""
            QMessageBox {
                min-width: 440px;
            }
            QMessageBox QLabel {
                font-size: 13px;
                min-width: 380px;
            }
            QMessageBox QPushButton {
                min-width: 130px;
                min-height: 40px;
                font-size: 13px;
                font-weight: bold;
                padding: 10px 18px;
                margin: 4px;
            }
        """)
        msg.exec()

        clicked = msg.clickedButton()
        if clicked == replace_btn:
            return "replace_text"
        if clicked == keep_btn:
            return "keep_text"
        return None

    def _toggle_record(self) -> None:
        if self._transcribing:
            return
        self._update_active_mic_label()
        if self.controller.is_recording():
            self.controller.stop_recording()
            return
        if self.controller.has_recording():
            choice = self._confirm_overwrite_recording()
            if choice is None:
                return
            self._record_replace_mode = choice
        else:
            self._record_replace_mode = None
        self._release_slide_audio_locks()
        self.controller.start_recording()

    def _clear(self) -> None:
        if self.is_busy():
            return
        if not self.controller.has_recording():
            return
        reply = QMessageBox.question(
            self,
            "Clear recording",
            "Remove the recording and caption for this image?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            self._release_slide_audio_locks()
            if self.controller.delete_recording():
                self.recording_cleared.emit()
            else:
                QMessageBox.warning(
                    self,
                    "Clear recording",
                    "Could not delete the audio file. Stop playback and try again.",
                )
