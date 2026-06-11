"""
Main Window for Desktop Video Uploader Application
"""

import os
import json

from PyQt6.QtWidgets import (
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QLabel,
    QStatusBar,
    QTabWidget,
)
from PyQt6.QtCore import Qt, QTimer

from settings_widget import SettingsWidget
from video_editor_tab import VideoEditorTab
from version import APP_VERSION
from description_tab import DescriptionTab

_LEGACY_TTS_SETTING_KEYS = (
    "azure",
    "azure_speech_key",
    "azure_speech_region",
    "azure_key",
    "azure_region",
    "speech_key",
    "speech_region",
    "tts_voice",
    "tts_engine",
    "azure_tts",
    "use_azure_tts",
    "voice",
    "speed",
)


def _strip_legacy_tts_settings(app_settings: dict | None) -> dict:
    """Drop Azure TTS / synthetic-voice keys from persisted settings (STT + mic only now)."""
    if not isinstance(app_settings, dict):
        return {}
    cleaned = dict(app_settings)
    for key in _LEGACY_TTS_SETTING_KEYS:
        cleaned.pop(key, None)
    # Recorded voice is now muxed into the output video (no separate Clipchamp export).
    cleaned["skip_audio_mux"] = False
    if cleaned.get("voice_source") == "my_voice":
        cleaned["voice_source"] = "recorded"
    return cleaned


class MainWindow(QMainWindow):
    """Main application window."""

    def __init__(self):
        super().__init__()
        self.settings_widget = None
        self.settings_file = os.path.join(
            os.path.dirname(os.path.abspath(__file__)),
            "app_settings.json",
        )
        self._loaded_app_settings = None
        self.folder_settings = {}
        self.last_output_folder = "output"
        self.last_draft_path = None
        self.load_settings()
        from draft_workspace import cleanup_stale_project_asset_dirs

        cleanup_stale_project_asset_dirs(os.path.dirname(os.path.abspath(__file__)))
        self.setup_ui()

    def closeEvent(self, event):
        if hasattr(self, "video_editor_tab") and not self.video_editor_tab.confirm_close():
            event.ignore()
            return
        try:
            self.save_settings()
        except Exception as exc:
            print(f"DEBUG: Error during application close: {exc}")
        event.accept()

    def save_settings(self):
        try:
            settings_data = {}
            existing_voice_recording = {}
            if os.path.exists(self.settings_file):
                try:
                    with open(self.settings_file, encoding="utf-8") as handle:
                        existing_data = json.load(handle)
                    app = existing_data.get("app_settings", {})
                    existing_voice_recording = dict(app.get("voice_recording", {}))
                except Exception:
                    pass

            if self.settings_widget:
                settings_data["app_settings"] = self.settings_widget.get_settings()
                widget_folders = settings_data["app_settings"].get("folders", {})
                if widget_folders:
                    self.folder_settings.update(widget_folders)
                settings_data["app_settings"]["folders"] = dict(self.folder_settings)
                if widget_folders:
                    settings_data["app_settings"]["folders"].update(widget_folders)
                if existing_voice_recording:
                    settings_data["app_settings"]["voice_recording"] = existing_voice_recording

            settings_data["last_output_folder"] = self.last_output_folder
            draft_path = None
            if hasattr(self, "video_editor_tab"):
                draft_path = getattr(self.video_editor_tab, "_last_loaded_draft_path", None)
            if not draft_path:
                draft_path = self.last_draft_path
            if draft_path:
                settings_data["last_draft_path"] = draft_path
            if "app_settings" in settings_data:
                settings_data["app_settings"] = _strip_legacy_tts_settings(
                    settings_data["app_settings"]
                )
            with open(self.settings_file, "w", encoding="utf-8") as handle:
                json.dump(settings_data, handle, indent=2, ensure_ascii=False)
        except Exception as exc:
            print(f"DEBUG: Error saving settings: {exc}")

    def load_settings(self):
        try:
            if not os.path.exists(self.settings_file):
                self.folder_settings = {
                    "drafts": os.path.join(os.path.expanduser("~"), "PocketLawyerDrafts"),
                    "last_video_output": "output",
                }
                return

            with open(self.settings_file, encoding="utf-8") as handle:
                settings_data = json.load(handle)

            self.last_output_folder = settings_data.get("last_output_folder", "output")
            self.last_draft_path = settings_data.get("last_draft_path")
            app_settings = _strip_legacy_tts_settings(settings_data.get("app_settings", {}))
            self._loaded_app_settings = dict(app_settings)
            if app_settings != settings_data.get("app_settings", {}):
                settings_data["app_settings"] = app_settings
                with open(self.settings_file, "w", encoding="utf-8") as handle:
                    json.dump(settings_data, handle, indent=2, ensure_ascii=False)
            self.folder_settings = dict(app_settings.get("folders", {}))
            if "drafts" not in self.folder_settings:
                self.folder_settings["drafts"] = os.path.join(
                    os.path.expanduser("~"),
                    "PocketLawyerDrafts",
                )
            self.folder_settings.setdefault("last_video_output", self.last_output_folder)
            self._apply_loaded_settings_to_widget()
            if hasattr(self, "video_editor_tab"):
                self.video_editor_tab.refresh_caption_modes()
        except Exception as exc:
            print(f"DEBUG: Error loading settings: {exc}")
            self.last_output_folder = "output"
            self.folder_settings = {
                "drafts": os.path.join(os.path.expanduser("~"), "PocketLawyerDrafts"),
                "last_video_output": "output",
            }
            self._loaded_app_settings = None

    def _apply_loaded_settings_to_widget(self) -> None:
        if not self.settings_widget or not self._loaded_app_settings:
            return
        app_settings = dict(self._loaded_app_settings)
        loaded_folders = dict(app_settings.get("folders", {}))
        loaded_folders.update(self.folder_settings)
        if loaded_folders:
            app_settings["folders"] = loaded_folders
        folders = app_settings.get("folders") or {}
        saved_output = (app_settings.get("output_folder") or folders.get("last_video_output") or "").strip()
        if saved_output:
            app_settings["output_folder"] = saved_output
            self.last_output_folder = saved_output
            self.folder_settings["last_video_output"] = saved_output
        elif not (app_settings.get("output_folder") or "").strip():
            app_settings["output_folder"] = self.last_output_folder
        self.settings_widget.set_settings(app_settings)
        self._sync_folder_settings_from_widget()

    def _sync_folder_settings_from_widget(self) -> None:
        if not self.settings_widget:
            return
        folders = self.settings_widget.get_settings().get("folders", {})
        if folders:
            self.folder_settings.update(folders)

    def _on_settings_changed(self) -> None:
        self._sync_folder_settings_from_widget()
        if self.settings_widget:
            app = self.settings_widget.get_settings()
            output_folder = (app.get("output_folder") or "").strip()
            if output_folder:
                self.last_output_folder = output_folder
                self.folder_settings["last_video_output"] = output_folder
            drafts = (app.get("folders") or {}).get("drafts", "")
            if drafts:
                self.folder_settings["drafts"] = drafts
        self.save_settings()

    def sync_output_folder_for_bundle(self, bundle_dir: str | None) -> None:
        """Point Settings → Output Folder at ``<draft>/OutputVideo``."""
        if not bundle_dir or not self.settings_widget:
            return
        from draft_bundle import bundle_output_video_dir

        folder = bundle_output_video_dir(bundle_dir)
        self.settings_widget.set_output_folder(folder)
        self.last_output_folder = folder
        self.folder_settings["last_video_output"] = folder

    def _on_tab_changed(self, index: int) -> None:
        widget = self.tab_widget.widget(index) if index >= 0 else None
        if widget is getattr(self, "description_tab", None):
            self.description_tab.refresh_and_generate()

    def get_drafts_folder(self) -> str:
        if self.settings_widget:
            path = self.settings_widget.get_drafts_folder_path()
            if path:
                return path
        return self.folder_settings.get(
            "drafts",
            os.path.join(os.path.expanduser("~"), "PocketLawyerDrafts"),
        )

    def get_wav_files_folder(self):
        """Active group's draft bundle audio folder."""
        tab = getattr(self, "video_editor_tab", None)
        if tab is None or tab.active_group_index < 0:
            return None
        groups = getattr(tab, "groups_data", [])
        idx = tab.active_group_index
        if 0 <= idx < len(groups):
            widget = groups[idx].get("widget")
            if widget and hasattr(widget, "_get_wav_folder"):
                try:
                    return widget._get_wav_folder()
                except RuntimeError:
                    return None
        return None

    def get_last_video_output_folder(self) -> str:
        return self.folder_settings.get("last_video_output", self.last_output_folder)

    def update_last_video_output_folder(self, folder_path: str) -> None:
        self.folder_settings["last_video_output"] = folder_path
        self.last_output_folder = folder_path
        self.save_settings()

    def setup_ui(self):
        self.setWindowTitle("Image to Video For Social Media Maker")
        self.resize(1280, 820)
        self.setMinimumSize(880, 640)

        central_widget = QWidget()
        central_widget.setStyleSheet("QWidget { background-color: #f0f0f0; }")
        self.setCentralWidget(central_widget)

        main_layout = QVBoxLayout(central_widget)
        self.tab_widget = QTabWidget()
        main_layout.addWidget(self.tab_widget)

        self.video_editor_tab = VideoEditorTab(self)
        self.tab_widget.addTab(self.video_editor_tab, "Video Editor")

        self.settings_widget = SettingsWidget()
        self.settings_widget.settings_changed.connect(self.video_editor_tab.refresh_caption_modes)
        self.settings_widget.settings_changed.connect(self._on_settings_changed)
        self._apply_loaded_settings_to_widget()
        self.tab_widget.addTab(self.settings_widget, "Settings")

        self.description_tab = DescriptionTab(self)
        self.tab_widget.addTab(self.description_tab, "Description")
        self.tab_widget.currentChanged.connect(self._on_tab_changed)

        if hasattr(self.video_editor_tab, "apply_video_format_from_settings"):
            self.video_editor_tab.apply_video_format_from_settings()

        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("Ready")

        version_label = QLabel(f"v{APP_VERSION}")
        version_label.setStyleSheet("color: #888888; padding-right: 8px;")
        self.status_bar.addPermanentWidget(version_label)
        self.video_editor_tab.status_bar = self.status_bar

        QTimer.singleShot(0, self._restore_last_draft_on_startup)

    def remember_last_draft_path(self, draft_path: str | None) -> None:
        path = (draft_path or "").strip()
        self.last_draft_path = path or None
        self.save_settings()

    def _restore_last_draft_on_startup(self) -> None:
        path = (self.last_draft_path or "").strip()
        if not path:
            return
        if hasattr(self, "video_editor_tab"):
            self.video_editor_tab.try_restore_last_draft(path)
