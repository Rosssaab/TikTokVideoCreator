"""
Settings Widget for Desktop Video Uploader Application
"""

import os

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel, QComboBox, QSpinBox,
    QPushButton, QLineEdit, QFileDialog, QGroupBox, QDoubleSpinBox, QScrollArea,
    QButtonGroup, QRadioButton, QMessageBox, QCheckBox, QSlider,
)
from PyQt6.QtCore import pyqtSignal, Qt
from PyQt6.QtGui import QFont

class SettingsWidget(QWidget):
    """Widget for managing video settings"""

    settings_changed = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.bg_color = (0, 0, 0, 128)  # Semi-transparent black
        from live_mic_monitor import LiveMicEnhanceMonitor

        self._live_mic = LiveMicEnhanceMonitor(self)
        self._live_mic.status_changed.connect(self._on_live_mic_status)
        self._live_mic.active_changed.connect(self._on_live_mic_active_changed)
        self.setup_ui()

    def setup_ui(self):
        """Setup the user interface"""
        layout = QVBoxLayout(self)
        layout.setSpacing(4)  # Reduce spacing between groups
        layout.setContentsMargins(8, 8, 8, 8)  # Reduce padding around the widget
        
        # Create a scroll area to handle overflow
        from PyQt6.QtCore import Qt
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll_area.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        
        # Create a container widget for the scroll area
        container_widget = QWidget()
        container_layout = QVBoxLayout(container_widget)
        container_layout.setSpacing(4)
        container_layout.setContentsMargins(4, 4, 4, 4)
        
        # Video Style and Format combined group
        video_group = QGroupBox("Video Settings")
        video_layout = QGridLayout(video_group)
        video_layout.setSpacing(4)  # Reduce spacing between rows
        video_layout.setContentsMargins(6, 6, 6, 6)  # Reduce padding inside group
        
        # Row 0: Format
        video_layout.addWidget(QLabel("Format:"), 0, 0)
        self.format_combo = QComboBox()
        self.format_combo.addItems([
            'TikTok Portrait (9:16)', 'Instagram Square (1:1)', 'YouTube Landscape (16:9)', 'All'
        ])
        self.format_combo.currentTextChanged.connect(self.on_format_changed)
        video_layout.addWidget(self.format_combo, 0, 1)
        
        # Row 1: Transition and Quality
        video_layout.addWidget(QLabel("Transition:"), 1, 0)
        self.transition_combo = QComboBox()
        self.transition_combo.addItems(['None', 'Crossfade', 'Fade In/Out', 'Zoom In', 'Zoom Out', 'Slide Left', 'Slide Right', 'Slide Up', 'Slide Down', 'Wipe Left', 'Wipe Right', 'Dissolve', 'Blur Transition'])
        self.transition_combo.currentTextChanged.connect(self.on_transition_changed)
        video_layout.addWidget(self.transition_combo, 1, 1)
        
        video_layout.addWidget(QLabel("Output Quality:"), 1, 2)
        self.quality_combo = QComboBox()
        from video_formats import OUTPUT_QUALITY_CHOICES
        for key, label in OUTPUT_QUALITY_CHOICES:
            self.quality_combo.addItem(label, key)
        self.quality_combo.setCurrentIndex(1)  # 720p — TikTok recommended
        self.quality_combo.currentIndexChanged.connect(self.on_quality_changed)
        video_layout.addWidget(self.quality_combo, 1, 3)
        
        # Row 2: Transition Duration and FPS
        video_layout.addWidget(QLabel("Transition Duration:"), 2, 0)
        self.transition_duration_spin = QDoubleSpinBox()
        self.transition_duration_spin.setRange(0.1, 1.0)
        self.transition_duration_spin.setValue(0.3)
        self.transition_duration_spin.setSuffix(" s")
        self.transition_duration_spin.setSingleStep(0.1)
        self.transition_duration_spin.setToolTip("Duration of transition effect in seconds (0.1 to 1.0)")
        self.transition_duration_spin.valueChanged.connect(self.on_setting_changed)
        video_layout.addWidget(self.transition_duration_spin, 2, 1)
        
        video_layout.addWidget(QLabel("FPS:"), 2, 2)
        self.fps_spin = QSpinBox()
        self.fps_spin.setRange(15, 60)
        self.fps_spin.setValue(30)
        self.fps_spin.valueChanged.connect(self.on_setting_changed)
        video_layout.addWidget(self.fps_spin, 2, 3)
        
        # Apply styling to ComboBoxes
        self.apply_combo_box_styling(self.transition_combo)
        self.apply_combo_box_styling(self.format_combo)
        self.apply_combo_box_styling(self.quality_combo)
        
        container_layout.addWidget(video_group)
        
        # Text and caption settings
        text_voice_group = QGroupBox("Text & Caption Settings")
        text_voice_layout = QGridLayout(text_voice_group)
        text_voice_layout.setSpacing(4)
        text_voice_layout.setContentsMargins(6, 6, 6, 6)
        
        text_voice_layout.addWidget(QLabel("Text Background:"), 0, 0)
        self.bg_combo = QComboBox()
        self.bg_combo.addItems(['None', 'Solid', 'Gradient', 'Blur'])
        self.bg_combo.currentTextChanged.connect(self.on_setting_changed)
        text_voice_layout.addWidget(self.bg_combo, 0, 1)
        
        text_voice_layout.addWidget(QLabel("BG Color:"), 0, 2)
        self.bg_color_btn = QPushButton()
        self.bg_color_btn.setFixedSize(50, 20)
        self.bg_color_btn.setStyleSheet("background-color: rgba(0, 0, 0, 0.5); border: 1px solid black;")
        self.bg_color_btn.clicked.connect(self.choose_bg_color)
        text_voice_layout.addWidget(self.bg_color_btn, 0, 3)

        text_voice_layout.addWidget(QLabel("Padding:"), 1, 0)
        self.padding_spin = QSpinBox()
        self.padding_spin.setRange(0, 50)
        self.padding_spin.setValue(10)
        self.padding_spin.setSuffix(" px")
        self.padding_spin.valueChanged.connect(self.on_setting_changed)
        text_voice_layout.addWidget(self.padding_spin, 1, 1)

        text_voice_layout.addWidget(QLabel("Text Display:"), 2, 0)
        
        # Create radio button group for text display options
        self.text_display_group = QButtonGroup()
        
        self.text_display_all_radio = QRadioButton("Show All Words")
        self.text_display_all_radio.setChecked(True)
        self.text_display_all_radio.toggled.connect(self.on_setting_changed)
        self.text_display_group.addButton(self.text_display_all_radio)
        
        self.text_display_progressive_radio = QRadioButton("Progressive (Word by Word)")
        self.text_display_progressive_radio.toggled.connect(self.on_setting_changed)
        self.text_display_group.addButton(self.text_display_progressive_radio)
        
        self.text_display_highlight_radio = QRadioButton("Highlight Words")
        self.text_display_highlight_radio.toggled.connect(self.on_setting_changed)
        self.text_display_group.addButton(self.text_display_highlight_radio)
        
        # Add radio buttons to layout
        text_voice_layout.addWidget(self.text_display_all_radio, 2, 1)
        text_voice_layout.addWidget(self.text_display_progressive_radio, 2, 2)
        text_voice_layout.addWidget(self.text_display_highlight_radio, 2, 3)

        self.apply_combo_box_styling(self.bg_combo)

        container_layout.addWidget(text_voice_group)

        mic_group = QGroupBox("Microphone Enhancement")
        mic_layout = QGridLayout(mic_group)
        mic_layout.setSpacing(4)
        mic_layout.setContentsMargins(6, 6, 6, 6)

        mic_help = QLabel(
            "Enhancement is applied after you finish recording each slide (not while recording). "
            "Use live preview below to hear how settings will sound while you speak, "
            "then Save settings for all future recordings."
        )
        mic_help.setWordWrap(True)
        mic_help.setStyleSheet("color: #555; font-size: 10px;")
        mic_layout.addWidget(mic_help, 0, 0, 1, 4)

        self.mic_enhance_enabled = QCheckBox("Apply enhancement to slide recordings")
        self.mic_enhance_enabled.setChecked(True)
        self.mic_enhance_enabled.setToolTip(
            "When on, filters below are saved into each slide WAV (used in exported video)"
        )
        self.mic_enhance_enabled.toggled.connect(self.on_setting_changed)
        mic_layout.addWidget(self.mic_enhance_enabled, 1, 0, 1, 4)

        mic_layout.addWidget(QLabel("Processing boost:"), 2, 0)
        self.mic_gain_spin = QDoubleSpinBox()
        self.mic_gain_spin.setRange(0.25, 3.0)
        self.mic_gain_spin.setSingleStep(0.05)
        self.mic_gain_spin.setValue(1.0)
        self.mic_gain_spin.setToolTip("Boost during noise/echo processing (1.0 = normal)")
        self.mic_gain_spin.valueChanged.connect(self.on_setting_changed)
        mic_layout.addWidget(self.mic_gain_spin, 2, 1)

        mic_layout.addWidget(QLabel("Saved / video volume:"), 2, 2)
        self.mic_output_gain_spin = QDoubleSpinBox()
        self.mic_output_gain_spin.setRange(0.5, 8.0)
        self.mic_output_gain_spin.setSingleStep(0.25)
        self.mic_output_gain_spin.setValue(3.5)
        self.mic_output_gain_spin.setToolTip(
            "Voice loudness for in-app playback, saved slide audio, and exported video"
        )
        self.mic_output_gain_spin.valueChanged.connect(self.on_setting_changed)
        mic_layout.addWidget(self.mic_output_gain_spin, 2, 3)

        self.mic_highpass_check = QCheckBox("High-pass filter")
        self.mic_highpass_check.setChecked(True)
        self.mic_highpass_check.setToolTip("Cuts low rumble and room boom that cheap mics pick up")
        self.mic_highpass_check.toggled.connect(self.on_setting_changed)
        mic_layout.addWidget(self.mic_highpass_check, 3, 0, 1, 2)

        self.mic_highpass_hz = QSpinBox()
        self.mic_highpass_hz.setRange(40, 300)
        self.mic_highpass_hz.setValue(100)
        self.mic_highpass_hz.setSuffix(" Hz")
        self.mic_highpass_hz.valueChanged.connect(self.on_setting_changed)
        mic_layout.addWidget(self.mic_highpass_hz, 3, 2, 1, 2)

        def _mic_slider_row(row: int, label: str, attr: str, tooltip: str):
            mic_layout.addWidget(QLabel(label), row, 0)
            slider = QSlider(Qt.Orientation.Horizontal)
            slider.setRange(0, 100)
            slider.setValue(50)
            slider.setToolTip(tooltip)
            value_label = QLabel("50")
            value_label.setMinimumWidth(28)

            def _update(v, s=slider, lbl=value_label):
                lbl.setText(str(v))
                self.on_setting_changed()

            slider.valueChanged.connect(_update)
            setattr(self, attr, slider)
            setattr(self, f"{attr}_label", value_label)
            mic_layout.addWidget(slider, row, 1, 1, 2)
            mic_layout.addWidget(value_label, row, 3)

        _mic_slider_row(
            4,
            "Noise reduction:",
            "mic_noise_reduction",
            "Spectral noise removal — higher = cleaner but can sound thinner",
        )
        _mic_slider_row(
            5,
            "Echo reduction:",
            "mic_echo_reduction",
            "Tames room echo and mic bleed — higher = drier voice",
        )
        _mic_slider_row(
            6,
            "Noise gate:",
            "mic_noise_gate",
            "Cuts quiet background between words — helps trailing echo",
        )

        self.mic_compressor_check = QCheckBox("Soft compressor (evens volume)")
        self.mic_compressor_check.setChecked(True)
        self.mic_compressor_check.toggled.connect(self.on_setting_changed)
        mic_layout.addWidget(self.mic_compressor_check, 7, 0, 1, 4)

        test_title = QLabel("Live preview (uses mic chosen on Video Editor tab — wear headphones)")
        test_title.setStyleSheet("font-weight: bold; font-size: 11px; color: #333;")
        mic_layout.addWidget(test_title, 8, 0, 1, 4)

        test_btn_row = QHBoxLayout()
        test_btn_row.setSpacing(4)
        self.mic_live_start_btn = QPushButton("Start listening")
        self.mic_live_start_btn.setToolTip(
            "Hear your mic through the enhancement settings above while you speak"
        )
        self.mic_live_start_btn.clicked.connect(self._toggle_live_mic_preview)
        test_btn_row.addWidget(self.mic_live_start_btn)
        self.mic_save_btn = QPushButton("Save settings")
        self.mic_save_btn.setToolTip("Save mic enhancement for all future slide recordings")
        self.mic_save_btn.clicked.connect(self._save_mic_enhancement_settings)
        test_btn_row.addWidget(self.mic_save_btn)
        self.mic_reset_btn = QPushButton("Reset defaults")
        self.mic_reset_btn.setToolTip("Restore recommended default enhancement values")
        self.mic_reset_btn.clicked.connect(self._reset_mic_enhancement_settings)
        test_btn_row.addWidget(self.mic_reset_btn)
        mic_layout.addLayout(test_btn_row, 9, 0, 1, 4)

        mic_layout.addWidget(QLabel("Monitor volume:"), 10, 0)
        self.mic_monitor_volume_slider = QSlider(Qt.Orientation.Horizontal)
        self.mic_monitor_volume_slider.setRange(0, 200)
        self.mic_monitor_volume_slider.setValue(100)
        self.mic_monitor_volume_slider.setToolTip(
            "How loud you hear yourself during live preview — does not change saved slide audio"
        )
        self.mic_monitor_volume_slider.valueChanged.connect(self._on_live_mic_monitor_volume)
        self.mic_monitor_volume_slider.valueChanged.connect(self.on_setting_changed)
        mic_layout.addWidget(self.mic_monitor_volume_slider, 10, 1, 1, 2)
        self.mic_monitor_volume_label = QLabel("100%")
        self.mic_monitor_volume_label.setMinimumWidth(36)
        mic_layout.addWidget(self.mic_monitor_volume_label, 10, 3)

        self.mic_live_status = QLabel(
            "Click Start listening, speak, and adjust sliders until it sounds right. "
            "Then Save settings."
        )
        self.mic_live_status.setWordWrap(True)
        self.mic_live_status.setStyleSheet("color: #666; font-size: 10px;")
        mic_layout.addWidget(self.mic_live_status, 11, 0, 1, 4)

        from voice_audio_settings import load_voice_enhancement
        self.set_voice_enhancement(load_voice_enhancement())
        self._sync_live_mic_buttons()

        container_layout.addWidget(mic_group)
        
        # Timing and Screens combined
        timing_screens_group = QGroupBox("Timing & Screens")
        timing_screens_layout = QGridLayout(timing_screens_group)
        timing_screens_layout.setSpacing(4)
        timing_screens_layout.setContentsMargins(6, 6, 6, 6)
        
        # Row 0: Default Duration and Opening Screen
        timing_screens_layout.addWidget(QLabel("Default Duration:"), 0, 0)
        self.duration_spin = QDoubleSpinBox()
        self.duration_spin.setRange(1.0, 10.0)
        self.duration_spin.setValue(3.0)
        self.duration_spin.setSingleStep(0.5)
        self.duration_spin.valueChanged.connect(self.on_setting_changed)
        timing_screens_layout.addWidget(self.duration_spin, 0, 1)
        
        timing_screens_layout.addWidget(QLabel("Opening Screen:"), 0, 2)
        self.opening_screen_combo = QComboBox()
        self.opening_screen_combo.addItems(['Enabled', 'Disabled'])
        self.opening_screen_combo.currentTextChanged.connect(self.on_setting_changed)
        timing_screens_layout.addWidget(self.opening_screen_combo, 0, 3)
        
        # Row 1: Pause Between Groups and Opening Duration
        timing_screens_layout.addWidget(QLabel("Pause Between Groups:"), 1, 0)
        self.pause_spin = QDoubleSpinBox()
        self.pause_spin.setRange(0.3, 4.0)
        self.pause_spin.setValue(1.0)
        self.pause_spin.setSingleStep(0.1)
        self.pause_spin.setToolTip("Pause duration between video groups (0.3 to 4.0 seconds)")
        self.pause_spin.valueChanged.connect(self.on_setting_changed)
        timing_screens_layout.addWidget(self.pause_spin, 1, 1)
        
        timing_screens_layout.addWidget(QLabel("Opening Duration:"), 1, 2)
        self.opening_duration_spin = QDoubleSpinBox()
        self.opening_duration_spin.setRange(1.0, 10.0)
        self.opening_duration_spin.setValue(3.0)
        self.opening_duration_spin.setSingleStep(0.5)
        self.opening_duration_spin.valueChanged.connect(self.on_setting_changed)
        timing_screens_layout.addWidget(self.opening_duration_spin, 1, 3)
        
        # Row 2: Closing Screen and Duration
        timing_screens_layout.addWidget(QLabel("Closing Screen:"), 2, 0)
        self.closing_screen_combo = QComboBox()
        self.closing_screen_combo.addItems(['Enabled', 'Disabled'])
        self.closing_screen_combo.currentTextChanged.connect(self.on_setting_changed)
        timing_screens_layout.addWidget(self.closing_screen_combo, 2, 1)
        
        timing_screens_layout.addWidget(QLabel("Closing Duration:"), 2, 2)
        self.closing_duration_spin = QDoubleSpinBox()
        self.closing_duration_spin.setRange(1.0, 10.0)
        self.closing_duration_spin.setValue(2.0)
        self.closing_duration_spin.setSingleStep(0.5)
        self.closing_duration_spin.valueChanged.connect(self.on_setting_changed)
        timing_screens_layout.addWidget(self.closing_duration_spin, 2, 3)
        
        # Apply styling
        self.apply_combo_box_styling(self.opening_screen_combo)
        self.apply_combo_box_styling(self.closing_screen_combo)
        
        container_layout.addWidget(timing_screens_group)

        folders_group = QGroupBox("Draft Folders")
        folders_layout = QGridLayout(folders_group)
        folders_layout.setSpacing(4)
        folders_layout.setContentsMargins(6, 6, 6, 6)

        folders_layout.addWidget(QLabel("Drafts root folder:"), 0, 0)
        self.drafts_folder_edit = QLineEdit()
        self.drafts_folder_edit.setText("")
        self.drafts_folder_edit.setPlaceholderText(
            "e.g. D:/Videos/Drafts — outside this app folder"
        )
        self.drafts_folder_edit.setToolTip(
            "Parent folder for all draft bundles. Images and voice recordings are stored "
            "inside each draft subfolder here — never inside the app project directory."
        )
        self.drafts_folder_edit.textChanged.connect(self.on_setting_changed)
        folders_layout.addWidget(self.drafts_folder_edit, 0, 1, 1, 3)

        drafts_browse_btn = QPushButton("Browse…")
        drafts_browse_btn.clicked.connect(self.browse_drafts_folder)
        folders_layout.addWidget(drafts_browse_btn, 1, 0, 1, 2)

        drafts_hint = QLabel(
            "New Group asks for a draft folder here. Each draft has its own images/ and audio/ subfolders."
        )
        drafts_hint.setWordWrap(True)
        drafts_hint.setStyleSheet("color: #666; font-size: 10px;")
        folders_layout.addWidget(drafts_hint, 2, 0, 1, 4)

        container_layout.addWidget(folders_group)
        
        # Output settings
        output_group = QGroupBox("Output Settings")
        output_layout = QGridLayout(output_group)
        output_layout.setSpacing(4)
        output_layout.setContentsMargins(6, 6, 6, 6)
        
        # Row 0: Output Format and Folder
        output_layout.addWidget(QLabel("Output Format:"), 0, 0)
        self.output_format_combo = QComboBox()
        self.output_format_combo.addItems(['MP4', 'AVI', 'MOV', 'MKV'])
        self.output_format_combo.currentTextChanged.connect(self.on_setting_changed)
        output_layout.addWidget(self.output_format_combo, 0, 1)
        
        output_layout.addWidget(QLabel("Output Folder:"), 0, 2)
        self.output_folder_edit = QLineEdit()
        self.output_folder_edit.setText("output")
        self.output_folder_edit.textChanged.connect(self.on_setting_changed)
        output_layout.addWidget(self.output_folder_edit, 0, 3)
        
        # Row 1: Browse button
        browse_btn = QPushButton("Browse")
        browse_btn.clicked.connect(self.browse_output_folder)
        output_layout.addWidget(browse_btn, 1, 0, 1, 2)
        
        # Apply styling
        self.apply_combo_box_styling(self.output_format_combo)
        
        container_layout.addWidget(output_group)
        
        # Custom dimensions (hidden by default)
        self.custom_dimensions_group = QGroupBox("Custom Dimensions")
        custom_layout = QGridLayout(self.custom_dimensions_group)
        custom_layout.setSpacing(4)
        custom_layout.setContentsMargins(6, 6, 6, 6)
        
        custom_layout.addWidget(QLabel("Width:"), 0, 0)
        self.width_spin = QSpinBox()
        self.width_spin.setRange(480, 1920)
        self.width_spin.setValue(1080)
        self.width_spin.setSuffix(" px")
        self.width_spin.valueChanged.connect(self.on_setting_changed)
        custom_layout.addWidget(self.width_spin, 0, 1)
        
        custom_layout.addWidget(QLabel("Height:"), 1, 0)
        self.height_spin = QSpinBox()
        self.height_spin.setRange(480, 1920)
        self.height_spin.setValue(1920)
        self.height_spin.setSuffix(" px")
        self.height_spin.valueChanged.connect(self.on_setting_changed)
        custom_layout.addWidget(self.height_spin, 1, 1)
        
        # Custom dimensions are hidden by default
        self.custom_dimensions_group.setVisible(False)
        
        # Set up the scroll area
        scroll_area.setWidget(container_widget)
        layout.addWidget(scroll_area)
        
        # Add tooltips
        self.transition_combo.setToolTip("""
Transition Effects:
• None: No transition between images
• Crossfade: Smooth blend between images
• Fade In/Out: New image fades in over old image
• Zoom In: New image zooms in from center
• Zoom Out: New image zooms out to fit frame
• Slide Left: New image slides in from right
• Slide Right: New image slides in from left
• Slide Up: New image slides in from bottom
• Slide Down: New image slides in from top
• Wipe Left: New image wipes from right to left
• Wipe Right: New image wipes from left to right
• Dissolve: Random dissolve effect
• Blur Transition: Blur effect during transition
        """)
        
        self.format_combo.setToolTip("""
Video Formats:
• TikTok Portrait (9:16): Vertical format for TikTok, Instagram Stories, YouTube Shorts
• Instagram Square (1:1): Square format for Instagram posts
• YouTube Landscape (16:9): Horizontal format for YouTube videos
• All: Generate all three formats sequentially
        """)
        
        self.quality_combo.setToolTip("""
Output resolution (TikTok portrait examples):
• 540p — Smaller files, faster export (540×960)
• 720p — TikTok recommended (720×1280)
• 1080p — Full HD (1080×1920)
• 1080p Best encoding — Full HD with higher bitrate
        """)
        
        self.bg_combo.setToolTip("""
Text Background:
• None: No background behind text
• Solid: Solid color background
• Gradient: Color gradient background
• Blur: Blurred background effect
        """)

    def _current_output_quality(self) -> str:
        data = self.quality_combo.currentData()
        if data:
            return str(data)
        from video_formats import normalize_output_quality
        return normalize_output_quality(self.quality_combo.currentText())

    def _sync_output_dimensions_from_quality(self):
        from video_formats import resolve_output_dimensions
        width, height = resolve_output_dimensions(
            self.format_combo.currentText(),
            self._current_output_quality(),
        )
        self.width_spin.setValue(width)
        self.height_spin.setValue(height)

    def on_quality_changed(self):
        """Update stored dimensions when output quality or format changes."""
        if self.format_combo.currentText() != 'Custom':
            self._sync_output_dimensions_from_quality()
        self.on_setting_changed()

    def on_format_changed(self):
        """Handle format change"""
        if self.format_combo.currentText() == 'Custom':
            self.custom_dimensions_group.setVisible(True)
        else:
            self.custom_dimensions_group.setVisible(False)
            self._sync_output_dimensions_from_quality()
        
        self.on_setting_changed()

    def choose_bg_color(self):
        """Choose background color"""
        from PyQt6.QtWidgets import QColorDialog
        
        color = QColorDialog.getColor()
        if color.isValid():
            self.bg_color = (color.red(), color.green(), color.blue(), 128)
            self.bg_color_btn.setStyleSheet(
                f"background-color: rgba({self.bg_color[0]}, {self.bg_color[1]}, {self.bg_color[2]}, 0.5); "
                "border: 1px solid black;"
            )
            self.on_setting_changed()

    def set_output_folder(self, folder: str, *, emit: bool = True) -> None:
        """Update the output folder field (used when the active draft changes)."""
        folder = (folder or "").strip()
        self.output_folder_edit.blockSignals(True)
        try:
            self.output_folder_edit.setText(folder)
        finally:
            self.output_folder_edit.blockSignals(False)
        if emit:
            self.on_setting_changed()

    def browse_output_folder(self):
        """Browse for output folder"""
        start = self.output_folder_edit.text().strip()
        folder = QFileDialog.getExistingDirectory(self, "Select Output Folder", start or "")
        if folder:
            self.set_output_folder(folder)

    def get_drafts_folder_path(self) -> str:
        path = self.drafts_folder_edit.text().strip()
        if path:
            return path
        return os.path.join(os.path.expanduser("~"), "PocketLawyerDrafts")

    def browse_drafts_folder(self):
        """Browse for the root folder that will contain all draft bundles."""
        start = self.get_drafts_folder_path()
        if start and not os.path.isdir(start):
            start = os.path.dirname(os.path.abspath(start)) or ""
        folder = QFileDialog.getExistingDirectory(
            self,
            "Select Drafts Root Folder",
            start or "",
        )
        if folder:
            self.drafts_folder_edit.setText(folder)

    def on_transition_changed(self):
        """Handle transition type change and adjust duration accordingly"""
        transition_type = self.transition_combo.currentText()
        
        # Define optimal durations for different transition types
        transition_durations = {
            'None': 0.0,
            'Crossfade': 0.5,
            'Fade In/Out': 0.6,
            'Zoom In': 0.4,
            'Zoom Out': 0.4,
            'Slide Left': 0.4,
            'Slide Right': 0.4,
            'Slide Up': 0.4,
            'Slide Down': 0.4,
            'Wipe Left': 0.4,
            'Wipe Right': 0.4,
            'Dissolve': 0.7,
            'Blur Transition': 0.8
        }
        
        # Get the optimal duration for this transition type
        optimal_duration = transition_durations.get(transition_type, 0.3)
        
        # Update the transition duration spin box
        if optimal_duration > 0:
            self.transition_duration_spin.setValue(optimal_duration)
            print(f"DEBUG: Transition changed to '{transition_type}', duration set to {optimal_duration}s")
        else:
            # For 'None' transition, set duration to minimum
            self.transition_duration_spin.setValue(0.1)
            print(f"DEBUG: Transition set to 'None', duration set to minimum")
        
        # Emit settings changed signal
        self.settings_changed.emit()
    
    def get_voice_enhancement(self) -> dict:
        return {
            "enabled": self.mic_enhance_enabled.isChecked(),
            "gain": self.mic_gain_spin.value(),
            "output_gain": self.mic_output_gain_spin.value(),
            "noise_reduction": self.mic_noise_reduction.value(),
            "highpass_enabled": self.mic_highpass_check.isChecked(),
            "highpass_hz": self.mic_highpass_hz.value(),
            "noise_gate": self.mic_noise_gate.value(),
            "echo_reduction": self.mic_echo_reduction.value(),
            "compressor": self.mic_compressor_check.isChecked(),
        }

    def set_voice_enhancement(self, settings: dict) -> None:
        from voice_audio_settings import normalize_voice_enhancement

        cfg = normalize_voice_enhancement(settings)
        self.mic_enhance_enabled.setChecked(cfg["enabled"])
        self.mic_gain_spin.setValue(cfg["gain"])
        self.mic_output_gain_spin.setValue(cfg.get("output_gain", 3.5))
        self.mic_noise_reduction.setValue(cfg["noise_reduction"])
        self.mic_noise_reduction_label.setText(str(cfg["noise_reduction"]))
        self.mic_echo_reduction.setValue(cfg["echo_reduction"])
        self.mic_echo_reduction_label.setText(str(cfg["echo_reduction"]))
        self.mic_noise_gate.setValue(cfg["noise_gate"])
        self.mic_noise_gate_label.setText(str(cfg["noise_gate"]))
        self.mic_highpass_check.setChecked(cfg["highpass_enabled"])
        self.mic_highpass_hz.setValue(cfg["highpass_hz"])
        self.mic_compressor_check.setChecked(cfg["compressor"])
    
    def on_setting_changed(self):
        """Handle setting change"""
        self.settings_changed.emit()
        if self._live_mic.is_active():
            self._live_mic.set_settings(self.get_voice_enhancement())

    def _sync_live_mic_buttons(self) -> None:
        active = self._live_mic.is_active()
        self.mic_live_start_btn.setText("Stop listening" if active else "Start listening")
        self.mic_save_btn.setEnabled(True)
        self.mic_reset_btn.setEnabled(True)

    def _on_live_mic_status(self, message: str) -> None:
        self.mic_live_status.setText(message)

    def _on_live_mic_active_changed(self, _active: bool) -> None:
        self._sync_live_mic_buttons()

    def _on_live_mic_monitor_volume(self, value: int) -> None:
        self.mic_monitor_volume_label.setText(f"{value}%")
        self._live_mic.set_monitor_volume(value / 100.0)

    def _toggle_live_mic_preview(self) -> None:
        if self._live_mic.is_active():
            self._live_mic.stop()
            self.mic_live_status.setText("Stopped. Click Save settings when you are happy with the sound.")
            return
        self._live_mic.set_monitor_volume(self.mic_monitor_volume_slider.value() / 100.0)
        self._live_mic.start(self.get_voice_enhancement())

    def _save_mic_enhancement_settings(self) -> None:
        from voice_audio_settings import save_voice_enhancement

        save_voice_enhancement(self.get_voice_enhancement())
        self.settings_changed.emit()
        self.mic_live_status.setText(
            "Mic settings saved — they will apply to all future slide recordings."
        )

    def _reset_mic_enhancement_settings(self) -> None:
        from voice_audio_settings import DEFAULT_VOICE_ENHANCEMENT

        reply = QMessageBox.question(
            self,
            "Reset mic settings",
            "Restore all microphone enhancement controls to their default values?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return
        self.set_voice_enhancement(DEFAULT_VOICE_ENHANCEMENT)
        if self._live_mic.is_active():
            self._live_mic.set_settings(self.get_voice_enhancement())
        self.on_setting_changed()
        self.mic_live_status.setText("Defaults restored. Adjust sliders or Save settings when ready.")

    def stop_live_mic_preview(self) -> None:
        self._live_mic.stop()

    def stop_mic_test(self) -> None:
        self.stop_live_mic_preview()

    def get_settings(self):
        """Get current settings"""
        return {
            'voice_source': 'recorded',
            'skip_audio_mux': False,
            'caption_from_voice': True,
            'transition': self.transition_combo.currentText().lower(),
            'transition_duration': self.transition_duration_spin.value(),
            'width': self.width_spin.value(),
            'height': self.height_spin.value(),
            'fps': self.fps_spin.value(),
            'quality': self._current_output_quality(),
            'background': self.bg_combo.currentText().lower(),
            'background_color': self.bg_color,
            'padding': self.padding_spin.value(),
            'text_display': self.get_text_display_mode(),
            'duration': self.duration_spin.value(),
            'pause': self.pause_spin.value(),
            'add_opening_screen': self.opening_screen_combo.currentText() == 'Enabled',
            'opening_duration': self.opening_duration_spin.value(),
            'add_closing_screen': self.closing_screen_combo.currentText() == 'Enabled',
            'closing_duration': self.closing_duration_spin.value(),
            'output_format': self.output_format_combo.currentText().lower(),
            'output_folder': self.output_folder_edit.text(),
            'format': self.format_combo.currentText(),
            'voice_enhancement': self.get_voice_enhancement(),
            'folders': {
                'drafts': self.get_drafts_folder_path(),
                'last_video_output': self.output_folder_edit.text().strip(),
            },
            'mic_monitor_volume': self.mic_monitor_volume_slider.value(),
        }
    
    def get_text_display_mode(self):
        if self.text_display_all_radio.isChecked():
            return 'show_all'
        if self.text_display_progressive_radio.isChecked():
            return 'frame_progressive'
        if self.text_display_highlight_radio.isChecked():
            return 'highlight'
        return 'show_all'

    def stop_preview(self):
        self.stop_live_mic_preview()

    def set_settings(self, settings):
        """Set settings from saved data"""

        
        # Set transition
        if 'transition' in settings:
            transition = settings['transition'].title()
            index = self.transition_combo.findText(transition)
            if index >= 0:
                self.transition_combo.setCurrentIndex(index)
        
        # Set transition duration
        if 'transition_duration' in settings:
            self.transition_duration_spin.setValue(settings['transition_duration'])
        
        # Set dimensions
        if 'width' in settings:
            self.width_spin.setValue(settings['width'])
        if 'height' in settings:
            self.height_spin.setValue(settings['height'])
        
        # Set other settings
        if 'fps' in settings:
            self.fps_spin.setValue(settings['fps'])
        if 'quality' in settings:
            from video_formats import normalize_output_quality
            quality_key = normalize_output_quality(settings['quality'])
            index = self.quality_combo.findData(quality_key)
            if index >= 0:
                self.quality_combo.setCurrentIndex(index)
        
        if 'background' in settings:
            bg = settings['background'].title()
            index = self.bg_combo.findText(bg)
            if index >= 0:
                self.bg_combo.setCurrentIndex(index)
        
        if 'background_color' in settings:
            self.bg_color = settings['background_color']
            self.bg_color_btn.setStyleSheet(
                f"background-color: rgba({self.bg_color[0]}, {self.bg_color[1]}, {self.bg_color[2]}, 0.5); "
                "border: 1px solid black;"
            )
        
        if 'padding' in settings:
            self.padding_spin.setValue(settings['padding'])
        
        # Set text display mode
        if 'text_display' in settings:
            text_display = settings['text_display']
            if text_display == 'show_all':
                self.text_display_all_radio.setChecked(True)
            elif text_display == 'progressive' or text_display == 'frame_progressive':
                self.text_display_progressive_radio.setChecked(True)
            elif text_display == 'highlight':
                self.text_display_highlight_radio.setChecked(True)
            else:
                self.text_display_all_radio.setChecked(True)  # Default fallback
            

        
        if 'duration' in settings:
            self.duration_spin.setValue(settings['duration'])
            
        if 'pause' in settings:
            self.pause_spin.setValue(settings['pause'])
        
        # Set opening/closing screen settings
        if 'add_opening_screen' in settings:
            if settings['add_opening_screen']:
                self.opening_screen_combo.setCurrentText('Enabled')
            else:
                self.opening_screen_combo.setCurrentText('Disabled')
        
        if 'opening_duration' in settings:
            self.opening_duration_spin.setValue(settings['opening_duration'])
        
        if 'add_closing_screen' in settings:
            if settings['add_closing_screen']:
                self.closing_screen_combo.setCurrentText('Enabled')
            else:
                self.closing_screen_combo.setCurrentText('Disabled')
        
        if 'closing_duration' in settings:
            self.closing_duration_spin.setValue(settings['closing_duration'])
        
        if 'output_format' in settings:
            fmt = settings['output_format'].upper()
            index = self.output_format_combo.findText(fmt)
            if index >= 0:
                self.output_format_combo.setCurrentIndex(index)
        
        if 'output_folder' in settings:
            self.output_folder_edit.blockSignals(True)
            try:
                self.output_folder_edit.setText(settings['output_folder'])
            finally:
                self.output_folder_edit.blockSignals(False)

        if 'folders' in settings and isinstance(settings['folders'], dict):
            drafts = settings['folders'].get('drafts')
            if drafts is not None and str(drafts).strip():
                self.drafts_folder_edit.blockSignals(True)
                try:
                    self.drafts_folder_edit.setText(str(drafts))
                finally:
                    self.drafts_folder_edit.blockSignals(False)
            
        if 'format' in settings:
            format_name = settings['format']
            index = self.format_combo.findText(format_name)
            if index >= 0:
                self.format_combo.setCurrentIndex(index)

        if 'voice_enhancement' in settings:
            self.set_voice_enhancement(settings['voice_enhancement'])

        if 'mic_monitor_volume' in settings:
            self.mic_monitor_volume_slider.blockSignals(True)
            try:
                self.mic_monitor_volume_slider.setValue(int(settings['mic_monitor_volume']))
                self.mic_monitor_volume_label.setText(f"{int(settings['mic_monitor_volume'])}%")
            finally:
                self.mic_monitor_volume_slider.blockSignals(False)

    def reset_settings(self):
        """Reset to default settings"""

        self.transition_combo.setCurrentIndex(0)
        self.transition_duration_spin.setValue(0.3)
        self.format_combo.setCurrentIndex(0)
        self.width_spin.setValue(1080)
        self.height_spin.setValue(1920)
        self.fps_spin.setValue(30)
        self.quality_combo.setCurrentIndex(1)  # 720p — TikTok recommended
        self.bg_combo.setCurrentIndex(0)
        self.padding_spin.setValue(10)
        
        # Reset text display mode to default
        self.text_display_all_radio.setChecked(True)

        self.duration_spin.setValue(3.0)
        self.pause_spin.setValue(1.0)
        self.opening_screen_combo.setCurrentIndex(0)  # Enabled
        self.opening_duration_spin.setValue(3.0)
        self.closing_screen_combo.setCurrentIndex(0)  # Enabled
        self.closing_duration_spin.setValue(2.0)
        self.output_format_combo.setCurrentIndex(0)
        self.output_folder_edit.setText("output")
        self.drafts_folder_edit.setText("")

        from voice_audio_settings import DEFAULT_VOICE_ENHANCEMENT
        self.set_voice_enhancement(DEFAULT_VOICE_ENHANCEMENT)
        
        # Reset colors
        self.bg_color = (0, 0, 0, 128)
        self.bg_color_btn.setStyleSheet(
            "background-color: rgba(0, 0, 0, 0.5); border: 1px solid black;"
        )
        
        # Re-apply styling to all ComboBoxes

        self.apply_combo_box_styling(self.transition_combo)
        self.apply_combo_box_styling(self.format_combo)
        self.apply_combo_box_styling(self.quality_combo)
        self.apply_combo_box_styling(self.bg_combo)
        self.apply_combo_box_styling(self.output_format_combo)
        self.apply_combo_box_styling(self.opening_screen_combo)
        self.apply_combo_box_styling(self.closing_screen_combo)
    
    def apply_combo_box_styling(self, combo_box):
        """Apply readable styling to a ComboBox"""
        combo_box.setStyleSheet("""
            QComboBox {
                background-color: white;
                color: black;
                border: 1px solid #ccc;
                border-radius: 4px;
                padding: 4px 8px;
                font-size: 12px;
                min-height: 20px;
            }
            QComboBox:hover {
                border: 1px solid #0078d4;
            }
            QComboBox:focus {
                border: 2px solid #0078d4;
            }
            QComboBox::drop-down {
                border: none;
                width: 20px;
            }
            QComboBox::down-arrow {
                image: none;
                border-left: 5px solid transparent;
                border-right: 5px solid transparent;
                border-top: 5px solid #666;
                margin-right: 5px;
            }
            QComboBox QAbstractItemView {
                background-color: white;
                color: black;
                border: 1px solid #ccc;
                border-radius: 4px;
                selection-background-color: #0078d4;
                selection-color: white;
                outline: none;
            }
            QComboBox QAbstractItemView::item {
                padding: 4px 8px;
                min-height: 20px;
            }
            QComboBox QAbstractItemView::item:hover {
                background-color: #e6f3ff;
                color: black;
            }
            QComboBox QAbstractItemView::item:selected {
                background-color: #0078d4;
                color: white;
            }
        """)
