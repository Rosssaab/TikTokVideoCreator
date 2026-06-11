"""Dialog for recording or importing per-slide voice narration."""

from __future__ import annotations

import os
import shutil

from PyQt6.QtCore import QUrl
from PyQt6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QPushButton,
    QLabel,
    QTableWidget,
    QTableWidgetItem,
    QFileDialog,
    QMessageBox,
    QHeaderView,
    QAbstractItemView,
    QWidget,
)
from PyQt6.QtMultimedia import (
    QMediaPlayer,
    QMediaCaptureSession,
    QMediaFormat,
    QMediaRecorder,
    QAudioInput,
)

from audio_input_devices import (
    create_playback_audio_output,
    load_saved_input_device_id,
    resolve_input_device,
    voice_debug,
)
from audio_convert import prepare_slide_recording
from slide_voice import preserve_raw_recording
from slide_audio import iter_slides, slide_storage_path, resolve_slide_audio


class VoiceRecorderDialog(QDialog):
    """Record or import audio for each slide."""

    def __init__(self, video_groups_data: list, wav_folder: str, parent=None):
        super().__init__(parent)
        self.video_groups_data = video_groups_data
        self.wav_folder = wav_folder
        self.slides = list(iter_slides(video_groups_data))
        self._recording_row: int | None = None
        self._capture_session = None
        self._recorder = None
        self._audio_input = None
        self._player = None
        self._audio_output = None

        os.makedirs(self.wav_folder, exist_ok=True)

        self.setWindowTitle("Record Your Voice — One File Per Slide")
        self.setMinimumSize(900, 520)
        self._build_ui()
        self._refresh_statuses()

    def _build_ui(self):
        layout = QVBoxLayout(self)

        intro = QLabel(
            "Record yourself reading each slide. Your recordings are saved with the draft "
            "and embedded in the video when you generate."
        )
        intro.setWordWrap(True)
        layout.addWidget(intro)

        self.table = QTableWidget(len(self.slides), 5)
        self.table.setHorizontalHeaderLabels(["Slide", "Text", "Status", "Record", "Import"])
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)

        for row, slide in enumerate(self.slides):
            self.table.setItem(row, 0, QTableWidgetItem(slide["label"]))
            text_item = QTableWidgetItem(slide["text"].replace("\n", " ")[:120])
            text_item.setToolTip(slide["text"])
            self.table.setItem(row, 1, text_item)
            self.table.setItem(row, 2, QTableWidgetItem(""))
        layout.addWidget(self.table)

        for row, slide in enumerate(self.slides):
            controls = QWidget()
            row_layout = QHBoxLayout(controls)
            row_layout.setContentsMargins(2, 2, 2, 2)

            record_btn = QPushButton("Record")
            record_btn.setProperty("slide_row", row)
            record_btn.clicked.connect(lambda _checked=False, r=row: self._toggle_record(r))
            row_layout.addWidget(record_btn)

            play_btn = QPushButton("Play")
            play_btn.clicked.connect(lambda _checked=False, r=row: self._play_row(r))
            row_layout.addWidget(play_btn)

            self.table.setCellWidget(row, 3, controls)

            import_btn = QPushButton("Import...")
            import_btn.clicked.connect(lambda _checked=False, r=row: self._import_row(r))
            self.table.setCellWidget(row, 4, import_btn)

        bottom = QHBoxLayout()
        open_folder_btn = QPushButton("Open Audio Folder")
        open_folder_btn.clicked.connect(self._open_folder)
        bottom.addWidget(open_folder_btn)
        bottom.addStretch()
        close_btn = QPushButton("Done")
        close_btn.clicked.connect(self.accept)
        bottom.addWidget(close_btn)
        layout.addLayout(bottom)

    def _slide_path(self, row: int) -> str:
        slide = self.slides[row]
        return slide_storage_path(self.wav_folder, slide["group_idx"], slide.get("img_idx"))

    def _refresh_statuses(self):
        for row in range(len(self.slides)):
            resolved = resolve_slide_audio(
                self.wav_folder, self.slides[row]["group_idx"], self.slides[row].get("img_idx")
            )
            if resolved and os.path.getsize(resolved) > 0:
                status = "Recorded"
            else:
                status = "Not recorded"
            item = self.table.item(row, 2)
            if item:
                item.setText(status)

    def _ensure_player(self):
        if self._player is None:
            self._audio_output = create_playback_audio_output(self)
            self._player = QMediaPlayer(self)
            self._player.setAudioOutput(self._audio_output)

    def _set_record_button_text(self, row: int, text: str):
        controls = self.table.cellWidget(row, 3)
        if not controls:
            return
        for btn in controls.findChildren(QPushButton):
            if btn.property("slide_row") == row:
                btn.setText(text)
                return
        buttons = controls.findChildren(QPushButton)
        if buttons:
            buttons[0].setText(text)

    def _stop_recording(self):
        path = None
        if self._recording_row is not None:
            path = self._slide_path(self._recording_row)
        if self._recorder is not None:
            self._recorder.stop()
        if path and os.path.exists(path) and os.path.getsize(path) > 0:
            try:
                prepare_slide_recording(path)
                preserve_raw_recording(path)
            except Exception as exc:
                voice_debug(f"VoiceRecorderDialog normalize failed: {exc}")
        if self._recording_row is not None:
            self._set_record_button_text(self._recording_row, "Record")
        self._recording_row = None
        self._refresh_statuses()

    def _toggle_record(self, row: int):
        if self._recording_row == row:
            self._stop_recording()
            return

        if self._recording_row is not None:
            self._stop_recording()

        path = self._slide_path(row)
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        if os.path.exists(path):
            os.remove(path)

        device = resolve_input_device(load_saved_input_device_id() or None)
        voice_debug(f"VoiceRecorderDialog recording with {device.description()} -> {path}")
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
        self._recorder.record()
        self._recording_row = row
        self._set_record_button_text(row, "Stop")
        self.table.item(row, 2).setText("Recording...")

    def closeEvent(self, event):
        self._stop_recording()
        if self._player is not None:
            self._player.stop()
        super().closeEvent(event)

    def _play_row(self, row: int):
        resolved = resolve_slide_audio(
            self.wav_folder, self.slides[row]["group_idx"], self.slides[row].get("img_idx")
        )
        if not resolved:
            QMessageBox.information(self, "Play", "No recording for this slide yet.")
            return
        self._ensure_player()
        self._player.setSource(QUrl.fromLocalFile(os.path.abspath(resolved)))
        self._player.play()

    def _import_row(self, row: int):
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Import audio for slide",
            self.wav_folder,
            "Audio Files (*.wav *.mp3 *.m4a *.aac);;All Files (*)",
        )
        if not path:
            return
        dest = self._slide_path(row)
        os.makedirs(os.path.dirname(dest) or ".", exist_ok=True)
        if path.lower().endswith(".wav"):
            shutil.copy2(path, dest)
        else:
            try:
                from moviepy import AudioFileClip

                clip = AudioFileClip(path)
                clip.write_audiofile(dest, logger=None)
                clip.close()
            except Exception as exc:
                QMessageBox.warning(self, "Import failed", f"Could not import audio:\n{exc}")
                return
        self._refresh_statuses()

    def _open_folder(self):
        import subprocess
        import sys

        folder = os.path.abspath(self.wav_folder)
        if sys.platform == "win32":
            os.startfile(folder)
        elif sys.platform == "darwin":
            subprocess.run(["open", folder], check=False)
        else:
            subprocess.run(["xdg-open", folder], check=False)
