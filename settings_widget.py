"""
Settings Widget for Desktop Video Uploader Application
"""

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel, QComboBox, QSpinBox,
    QPushButton, QLineEdit, QFileDialog, QGroupBox, QDoubleSpinBox, QScrollArea,
    QButtonGroup, QRadioButton, QMessageBox,
)
from PyQt6.QtCore import pyqtSignal, pyqtSlot
from PyQt6.QtGui import QFont

class SettingsWidget(QWidget):
    """Widget for managing video settings"""

    settings_changed = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.bg_color = (0, 0, 0, 128)  # Semi-transparent black
        self.preview_engine = None
        self.preview_thread = None
        self.is_preview_playing = False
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
        
        video_layout.addWidget(QLabel("Quality:"), 1, 2)
        self.quality_combo = QComboBox()
        self.quality_combo.addItems(['Low', 'Medium', 'High', 'Ultra'])
        self.quality_combo.setCurrentText('High')
        self.quality_combo.currentTextChanged.connect(self.on_setting_changed)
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
        
        # Text and Voice settings combined
        text_voice_group = QGroupBox("Text & Voice Settings")
        text_voice_layout = QGridLayout(text_voice_group)
        text_voice_layout.setSpacing(4)
        text_voice_layout.setContentsMargins(6, 6, 6, 6)
        
        # Row 0: Background and Voice
        text_voice_layout.addWidget(QLabel("Text Background:"), 0, 0)
        self.bg_combo = QComboBox()
        self.bg_combo.addItems(['None', 'Solid', 'Gradient', 'Blur'])
        self.bg_combo.currentTextChanged.connect(self.on_setting_changed)
        text_voice_layout.addWidget(self.bg_combo, 0, 1)
        
        text_voice_layout.addWidget(QLabel("Voice:"), 0, 2)
        self.voice_combo = QComboBox()
        self.voice_combo.setMinimumHeight(20)
        self.voice_combo.currentTextChanged.connect(self.on_voice_changed)
        text_voice_layout.addWidget(self.voice_combo, 0, 3)
        
        # Row 1: Background Color and Preview Button
        text_voice_layout.addWidget(QLabel("BG Color:"), 1, 0)
        self.bg_color_btn = QPushButton()
        self.bg_color_btn.setFixedSize(50, 20)
        self.bg_color_btn.setStyleSheet("background-color: rgba(0, 0, 0, 0.5); border: 1px solid black;")
        self.bg_color_btn.clicked.connect(self.choose_bg_color)
        text_voice_layout.addWidget(self.bg_color_btn, 1, 1)
        
        self.preview_btn = QPushButton("Preview Voice")
        self.preview_btn.setMinimumHeight(20)
        self.preview_btn.clicked.connect(self.preview_voice)
        text_voice_layout.addWidget(self.preview_btn, 1, 2, 1, 2)
        
        # Row 2: Padding and Speed
        text_voice_layout.addWidget(QLabel("Padding:"), 2, 0)
        self.padding_spin = QSpinBox()
        self.padding_spin.setRange(0, 50)
        self.padding_spin.setValue(10)
        self.padding_spin.setSuffix(" px")
        self.padding_spin.valueChanged.connect(self.on_setting_changed)
        text_voice_layout.addWidget(self.padding_spin, 2, 1)
        
        text_voice_layout.addWidget(QLabel("Speed:"), 2, 2)
        self.speed_spin = QDoubleSpinBox()
        self.speed_spin.setMinimumHeight(20)
        self.speed_spin.setRange(0.1, 3.0)
        self.speed_spin.setValue(1.0)
        self.speed_spin.setSingleStep(0.1)
        self.speed_spin.valueChanged.connect(self.on_setting_changed)
        text_voice_layout.addWidget(self.speed_spin, 2, 3)
        
        # Row 3: Pitch
        text_voice_layout.addWidget(QLabel("Pitch:"), 3, 0)
        self.pitch_spin = QDoubleSpinBox()
        self.pitch_spin.setMinimumHeight(20)
        self.pitch_spin.setRange(-20.0, 20.0)
        self.pitch_spin.setValue(0.0)
        self.pitch_spin.setSingleStep(0.5)
        self.pitch_spin.valueChanged.connect(self.on_setting_changed)
        text_voice_layout.addWidget(self.pitch_spin, 3, 1)
        
        # Row 4: Text Display Options
        text_voice_layout.addWidget(QLabel("Text Display:"), 4, 0)
        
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
        text_voice_layout.addWidget(self.text_display_all_radio, 4, 1)
        text_voice_layout.addWidget(self.text_display_progressive_radio, 4, 2)
        text_voice_layout.addWidget(self.text_display_highlight_radio, 4, 3)
        
        # Speed presets in a compact horizontal layout
        preset_layout = QHBoxLayout()
        preset_layout.setSpacing(2)
        
        speed_presets = [
            ("Slow 0.3", 0.3),
            ("Slow 0.5", 0.5),
            ("Normal", 1.0),
            ("Fast 1.5", 1.5),
            ("Fast 2.0", 2.0)
        ]
        
        for preset_name, preset_value in speed_presets:
            preset_btn = QPushButton(preset_name)
            preset_btn.setMaximumWidth(60)
            preset_btn.setMaximumHeight(20)
            preset_btn.clicked.connect(lambda checked, val=preset_value: self.speed_spin.setValue(val))
            preset_layout.addWidget(preset_btn)
        
        text_voice_layout.addLayout(preset_layout, 5, 0, 1, 4)
        
        # Apply styling
        self.apply_combo_box_styling(self.bg_combo)
        self.apply_combo_box_styling(self.voice_combo)
        
        # Load available voices
        self.load_available_voices()
        
        container_layout.addWidget(text_voice_group)
        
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
Video Quality:
• Low: Smaller file size, faster processing
• Medium: Balanced quality and file size
• High: Good quality for most purposes (recommended)
• Ultra: Maximum quality, larger file size
        """)
        
        self.bg_combo.setToolTip("""
Text Background:
• None: No background behind text
• Solid: Solid color background
• Gradient: Color gradient background
• Blur: Blurred background effect
        """)

    def on_format_changed(self):
        """Handle format change"""
        if self.format_combo.currentText() == 'Custom':
            self.custom_dimensions_group.setVisible(True)
        else:
            self.custom_dimensions_group.setVisible(False)
            # Set predefined dimensions
            if 'TikTok' in self.format_combo.currentText():
                self.width_spin.setValue(1080)
                self.height_spin.setValue(1920)
            elif 'Instagram' in self.format_combo.currentText():
                self.width_spin.setValue(1080)
                self.height_spin.setValue(1080)
            elif 'YouTube' in self.format_combo.currentText():
                self.width_spin.setValue(1920)
                self.height_spin.setValue(1080)
        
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

    def browse_output_folder(self):
        """Browse for output folder"""
        folder = QFileDialog.getExistingDirectory(self, "Select Output Folder")
        if folder:
            self.output_folder_edit.setText(folder)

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
    
    def on_setting_changed(self):
        """Handle setting change"""
        self.settings_changed.emit()
        
    def on_voice_changed(self):
        """Handle voice change"""
        self.on_setting_changed()
        
    def preview_voice(self):
        """Preview the selected voice"""
        if self.is_preview_playing:
            # Stop the preview
            self.stop_preview()
            return
            
        try:
            from tts_engines import tts_manager
            import threading
            import tempfile
            import os
            
            def speak_preview():
                try:
                    # Get selected voice info
                    selected_voice = self.voice_combo.currentText()
                    voice_info = self.voice_mapping.get(selected_voice, {})
                    
                    # Check if this is a separator or invalid selection
                    if not voice_info or selected_voice.startswith("──────────"):
                        print("DEBUG: Invalid voice selection for preview")
                        return
                    
                    # Get engine name and voice ID
                    engine_name = voice_info.get('engine_name', 'Microsoft Edge (Free)')
                    voice_id = voice_info.get('voice_id')
                    
                    # Preview text
                    preview_text = "Hello, this is a preview of the selected voice. How does it sound?"
                    
                    with tempfile.NamedTemporaryFile(suffix='.mp3', delete=False) as temp_file:
                        temp_path = temp_file.name
                    
                    # Get current speed setting
                    current_speed = self.speed_spin.value()
                    print(f"DEBUG: Preview voice - Speed setting: {current_speed}")
                    
                    # Get current pitch setting
                    current_pitch = self.pitch_spin.value()
                    print(f"DEBUG: Preview voice - Pitch setting: {current_pitch}")
                    
                    # Generate speech using the appropriate engine
                    success = tts_manager.generate_speech(
                        text=preview_text,
                        engine_name=engine_name,
                        voice_id=voice_id,
                        output_path=temp_path,
                        rate=current_speed,
                        volume=1.0,  # Use default volume
                        pitch=current_pitch
                    )
                    
                    play_path = temp_path
                    if not (success and os.path.exists(play_path) and os.path.getsize(play_path) > 0):
                        wav_path = os.path.splitext(temp_path)[0] + ".wav"
                        if os.path.exists(wav_path) and os.path.getsize(wav_path) > 0:
                            play_path = wav_path
                            success = True

                    if success and os.path.exists(play_path):
                        import subprocess
                        import platform

                        if platform.system() == "Windows":
                            os.startfile(play_path)
                        elif platform.system() == "Darwin":
                            subprocess.run(["afplay", play_path])
                        else:
                            subprocess.run(["aplay", play_path])

                        import time
                        time.sleep(3)
                        for path in {temp_path, os.path.splitext(temp_path)[0] + ".wav"}:
                            try:
                                if os.path.exists(path):
                                    os.unlink(path)
                            except OSError:
                                pass
                    else:
                        from PyQt6.QtCore import QMetaObject, Qt, Q_ARG
                        QMetaObject.invokeMethod(
                            self,
                            "_show_preview_voice_error",
                            Qt.ConnectionType.QueuedConnection,
                        )

                    self.preview_btn.setText("Preview Voice")
                    self.is_preview_playing = False
                    
                except Exception as e:
                    print(f"DEBUG: Error in voice preview: {e}")
                    self.preview_btn.setText("Preview Voice")
                    self.is_preview_playing = False
            
            # Start preview in a separate thread
            self.preview_thread = threading.Thread(target=speak_preview)
            self.preview_thread.daemon = True
            self.preview_thread.start()
            
            # Update UI
            self.preview_btn.setText("Stop Preview")
            self.is_preview_playing = True
            
        except Exception as e:
            print(f"DEBUG: Error starting voice preview: {e}")
            self.preview_btn.setText("Preview Voice")
            self.is_preview_playing = False
    
    @pyqtSlot()
    def _show_preview_voice_error(self):
        QMessageBox.warning(
            self,
            "Preview Voice",
            "Could not generate preview audio. Edge TTS may be blocked on your network — "
            "try selecting a System Voice (Offline) option instead.",
        )

    def stop_preview(self):
        """Stop the voice preview"""
        try:
            # Stop the current preview engine if it exists
            if hasattr(self, 'current_preview_engine') and self.current_preview_engine:
                try:
                    self.current_preview_engine.stop()
                except:
                    pass
                self.current_preview_engine = None
            
            # Reset the UI state
            self.is_preview_playing = False
            self.preview_btn.setText("Preview Voice")
            print("DEBUG: Voice preview stopped")
        except Exception as e:
            print(f"DEBUG: Error stopping voice preview: {e}")
    
    def load_available_voices(self):
        """Load available voices from multiple TTS engines, prioritizing free options"""
        try:
            from tts_engines import tts_manager
            
            self.voice_combo.clear()
            self.voice_mapping = {}
            
            # Get available engines
            engines = tts_manager.get_available_engines()
            print(f"DEBUG: Found {len(engines)} TTS engines")
            
            free_voices = {}
            paid_voices = {}
            
            # Load voices from each engine, separating free and paid
            for engine in engines:
                print(f"DEBUG: Loading voices from {engine.name}")
                voices = engine.get_available_voices()
                for voice in voices:
                    is_free = voice.get('is_free', engine.is_free)
                    free_indicator = " (FREE)" if is_free else ""
                    display_name = f"{engine.name} - {voice['name']}{free_indicator}"
                    voice_info = {
                        'engine_name': engine.name,
                        'voice_id': voice['id'],
                        'gender': voice.get('gender', 'Unknown'),
                        'base_rate': 1.0,
                        'pitch_offset': 0,
                        'volume': 1.0,
                        'is_free': is_free,
                    }
                    if is_free:
                        free_voices[display_name] = voice_info
                    else:
                        paid_voices[display_name] = voice_info
                    print(f"DEBUG: Added voice: {display_name} ({'FREE' if is_free else 'PAID'})")

            if not free_voices and not paid_voices:
                raise RuntimeError("No voices returned from TTS engines")
            
            # Add free voices first, then paid voices
            all_voices = {**free_voices, **paid_voices}
            
            # Populate combo box with free voices first
            for voice_name, voice_info in free_voices.items():
                self.voice_combo.addItem(voice_name)
                self.voice_mapping[voice_name] = voice_info
            
            # Add a separator if we have both free and paid voices
            if free_voices and paid_voices:
                self.voice_combo.addItem("────────── PREMIUM VOICES ──────────")
                self.voice_mapping["────────── PREMIUM VOICES ──────────"] = None
            
            # Add paid voices
            for voice_name, voice_info in paid_voices.items():
                self.voice_combo.addItem(voice_name)
                self.voice_mapping[voice_name] = voice_info
            
            print(f"DEBUG: Total voices loaded: {len(all_voices)} ({len(free_voices)} free, {len(paid_voices)} paid)")
            
            # Set default selection to first free voice
            if self.voice_combo.count() > 0:
                self.voice_combo.setCurrentIndex(0)
                
        except Exception as e:
            print(f"DEBUG: Error loading voices: {e}")
            # Fallback to basic voices
            self._add_fallback_voices()
    
    def _detect_ms_speech_voices(self):
        """Detect Microsoft Speech Platform voices from registry"""
        voices = {}
        try:
            import winreg
            
            # Microsoft Speech Platform registry paths
            registry_paths = [
                r"SOFTWARE\Microsoft\Speech\Voices\Tokens",
                r"SOFTWARE\WOW6432Node\Microsoft\Speech\Voices\Tokens",
                r"SOFTWARE\Microsoft\Speech Server\v11.0\Voices\Tokens"
            ]
            
            for base_path in registry_paths:
                try:
                    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, base_path) as key:
                        i = 0
                        while True:
                            try:
                                voice_key_name = winreg.EnumKey(key, i)
                                voice_key_path = f"{base_path}\\{voice_key_name}"
                                
                                with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, voice_key_path) as voice_key:
                                    try:
                                        # Get voice name
                                        voice_name = winreg.QueryValueEx(voice_key, "")[0]
                                        
                                        # Get voice attributes
                                        try:
                                            with winreg.OpenKey(voice_key, "Attributes") as attr_key:
                                                try:
                                                    gender = winreg.QueryValueEx(attr_key, "Gender")[0]
                                                    age = winreg.QueryValueEx(attr_key, "Age")[0]
                                                    language = winreg.QueryValueEx(attr_key, "Language")[0]
                                                    
                                                    # Create a clean name
                                                    clean_name = self._clean_voice_name(voice_name)
                                                    # Check for English language codes (409=US, 809=UK, 1009=CA)
                                                    if str(language) in ['409', '809', '1009'] or "en" in str(language).lower():
                                                        voices[clean_name] = {
                                                            'id': voice_key_name,
                                                            'name': voice_name,
                                                            'gender': gender,
                                                            'age': age,
                                                            'language': language,
                                                            'rate': 150,
                                                            'pitch': 0,
                                                            'volume': 1.0
                                                        }
                                                except:
                                                    # If attributes not found, still add the voice
                                                    clean_name = self._clean_voice_name(voice_name)
                                                    voices[clean_name] = {
                                                        'id': voice_key_name,
                                                        'name': voice_name,
                                                        'rate': 150,
                                                        'pitch': 0,
                                                        'volume': 1.0
                                                    }
                                        except:
                                            # If Attributes subkey doesn't exist
                                            clean_name = self._clean_voice_name(voice_name)
                                            voices[clean_name] = {
                                                'id': voice_key_name,
                                                'name': voice_name,
                                                'rate': 150,
                                                'pitch': 0,
                                                'volume': 1.0
                                            }
                                            
                                    except:
                                        pass  # Skip if we can't read the voice name
                                        
                                i += 1
                            except WindowsError:
                                break  # No more keys
                                
                except WindowsError:
                    continue  # Registry path doesn't exist
                    
        except Exception as e:
            print(f"DEBUG: Error detecting MS Speech voices: {e}")
            
        return voices
    
    def _clean_voice_name(self, voice_name):
        """Clean up voice names for display"""
        if not voice_name:
            return "Unknown Voice"
            
        # Extract voice name from different patterns
        import re
        
        # Pattern 1: "Microsoft David Desktop - English (United States)" -> "David (US)"
        match = re.search(r'Microsoft\s+(\w+)\s+Desktop.*?\(([^)]+)\)', voice_name)
        if match:
            name = match.group(1)
            region = match.group(2)
            if 'United States' in region:
                return f"{name} (US)"
            elif 'Great Britain' in region:
                return f"{name} (UK)"
            else:
                return f"{name} (English)"
        
        # Pattern 2: "Microsoft Server Speech Text to Speech Voice (en-US, Helen)" -> "Helen (US)"
        match = re.search(r'Microsoft\s+Server\s+Speech\s+Text\s+to\s+Speech\s+Voice\s*\([^,]+,\s*(\w+)\)', voice_name)
        if match:
            name = match.group(1)
            if 'en-US' in voice_name:
                return f"{name} (US)"
            elif 'en-GB' in voice_name:
                return f"{name} (UK)"
            elif 'en-CA' in voice_name:
                return f"{name} (CA)"
            else:
                return f"{name} (English)"
        
        # Pattern 3: Registry-style names like "TTS_MS_EN-US_DAVID_11.0" -> "David (US)"
        match = re.search(r'TTS_MS_EN-([A-Z]{2})_(\w+)_', voice_name)
        if match:
            region = match.group(1)
            name = match.group(2)
            if region == 'US':
                return f"{name} (US)"
            elif region == 'GB':
                return f"{name} (UK)"
            elif region == 'CA':
                return f"{name} (CA)"
            else:
                return f"{name} (English)"
        
        # Fallback: try to extract any word that looks like a name
        words = voice_name.replace('_', ' ').replace('-', ' ').split()
        for word in words:
            if word.isalpha() and len(word) > 2 and word not in ['Microsoft', 'Desktop', 'English', 'United', 'States', 'Great', 'Britain', 'Server', 'Speech', 'Text', 'Voice']:
                if 'US' in voice_name or 'United States' in voice_name:
                    return f"{word} (US)"
                elif 'UK' in voice_name or 'Great Britain' in voice_name:
                    return f"{word} (UK)"
                elif 'CA' in voice_name or 'Canada' in voice_name:
                    return f"{word} (CA)"
                else:
                    return f"{word} (English)"
        
        return "Unknown Voice"
    
    def _add_fallback_voices(self):
        """Add fallback voices when engine discovery fails."""
        self.voice_combo.clear()
        self.voice_mapping = {}

        for display, engine, voice_id in (
            ("Microsoft Edge (Free) - Guy (US Male) (FREE)", "Microsoft Edge (Free)", "en-US-GuyNeural"),
            ("Microsoft Edge (Free) - Jenny (US Female) (FREE)", "Microsoft Edge (Free)", "en-US-JennyNeural"),
            ("Microsoft Edge (Free) - Sonia (British Female) (FREE)", "Microsoft Edge (Free)", "en-GB-SoniaNeural"),
        ):
            self.voice_combo.addItem(display)
            self.voice_mapping[display] = {
                'engine_name': engine,
                'voice_id': voice_id,
                'base_rate': 1.0,
                'pitch_offset': 0,
                'volume': 1.0,
                'is_free': True,
            }

        if self.voice_combo.count() > 0:
            self.voice_combo.setCurrentIndex(0)


    def get_settings(self):
        """Get current settings"""
        return {
            'transition': self.transition_combo.currentText().lower(),
            'transition_duration': self.transition_duration_spin.value(),
            'width': self.width_spin.value(),
            'height': self.height_spin.value(),
            'fps': self.fps_spin.value(),
            'quality': self.quality_combo.currentText().lower(),
            'background': self.bg_combo.currentText().lower(),
            'background_color': self.bg_color,
            'padding': self.padding_spin.value(),
            'voice': self.voice_combo.currentText(),
            'speed': self.speed_spin.value(),
            'pitch': self.pitch_spin.value(),
            'text_display': self.get_text_display_mode(),

            'duration': self.duration_spin.value(),
            'pause': self.pause_spin.value(),
            'add_opening_screen': self.opening_screen_combo.currentText() == 'Enabled',
            'opening_duration': self.opening_duration_spin.value(),
            'add_closing_screen': self.closing_screen_combo.currentText() == 'Enabled',
            'closing_duration': self.closing_duration_spin.value(),
            'output_format': self.output_format_combo.currentText().lower(),
            'output_folder': self.output_folder_edit.text(),
            'format': self.format_combo.currentText()
        }
    
    def get_text_display_mode(self):
        """Get the current text display mode"""
        if self.text_display_all_radio.isChecked():
            return 'show_all'
        elif self.text_display_progressive_radio.isChecked():
            return 'frame_progressive'
        elif self.text_display_highlight_radio.isChecked():
            return 'highlight'
        else:
            return 'show_all'  # Default fallback
    
    def get_voice_config(self):
        """Get the voice configuration for the currently selected voice"""
        current_voice = self.voice_combo.currentText()
        print(f"DEBUG: get_voice_config - Current voice: '{current_voice}'")
        print(f"DEBUG: get_voice_config - Has voice_mapping: {hasattr(self, 'voice_mapping')}")
        if hasattr(self, 'voice_mapping'):
            print(f"DEBUG: get_voice_config - Voice mapping keys: {list(self.voice_mapping.keys())}")
            print(f"DEBUG: get_voice_config - Current voice in mapping: {current_voice in self.voice_mapping}")
        
        if hasattr(self, 'voice_mapping') and current_voice in self.voice_mapping:
            voice_config = self.voice_mapping[current_voice]
            print(f"DEBUG: get_voice_config - Found voice config: {voice_config}")
            if voice_config is None or current_voice.startswith("──────────"):
                print(f"DEBUG: get_voice_config - Separator selected, using first valid voice")
                return self._first_valid_voice_config()
            if voice_config.get('voice_id'):
                print(f"DEBUG: get_voice_config - Returning voice config: {voice_config}")
                return voice_config

        print(f"DEBUG: get_voice_config - Resolving first valid voice")
        return self._first_valid_voice_config()

    def _first_valid_voice_config(self):
        if hasattr(self, 'voice_mapping'):
            for name, cfg in self.voice_mapping.items():
                if cfg and cfg.get('voice_id') and not str(name).startswith("──────────"):
                    return cfg
        return {
            'engine_name': 'Microsoft Edge (Free)',
            'voice_id': 'en-US-GuyNeural',
            'base_rate': 1.0,
            'pitch_offset': 0,
            'volume': 1.0,
            'is_free': True,
        }
    
    def show_voice_installation_help(self):
        """Show help dialog for installing additional voices"""
        from PyQt6.QtWidgets import QMessageBox, QDialog, QVBoxLayout, QTextEdit, QPushButton, QHBoxLayout
        
        dialog = QDialog(self)
        dialog.setWindowTitle("Install Additional Voices")
        dialog.setModal(True)
        dialog.setFixedSize(600, 500)
        
        layout = QVBoxLayout(dialog)
        
        # Help text
        help_text = QTextEdit()
        help_text.setReadOnly(True)
        help_text.setHtml("""
        <h2>How to Install Additional TTS Voices</h2>
        
        <h3>🚀 EASY OPTION: Use the Voice Installer Script</h3>
        <p><b>Step 1:</b> Close this application</p>
        <p><b>Step 2:</b> Open Command Prompt in this folder</p>
        <p><b>Step 3:</b> Run: <code>python install_voices.py</code></p>
        <p><b>Step 4:</b> Choose which voices to install</p>
        <p><b>Step 5:</b> Restart this application</p>
        
        <h3>Option 1: Microsoft Speech Platform Voices (Manual)</h3>
        <p><b>Step 1:</b> Download Microsoft Speech Platform Runtime</p>
        <p>• Go to: <a href="https://www.microsoft.com/en-us/download/details.aspx?id=27224">Microsoft Speech Platform Download</a></p>
        <p>• Download "Microsoft Speech Platform - Runtime (Version 11)"</p>
        
        <p><b>Step 2:</b> Download Voice Packages</p>
        <p>• From the same page, download voice packages like:</p>
        <ul>
        <li>Microsoft Speech Platform - Voice (en-US, Helen) - Female</li>
        <li>Microsoft Speech Platform - Voice (en-US, George) - Male</li>
        <li>Microsoft Speech Platform - Voice (en-GB, Susan) - British Female</li>
        <li>Microsoft Speech Platform - Voice (en-GB, James) - British Male</li>
        </ul>
        
        <p><b>Step 3:</b> Install</p>
        <p>• Install Runtime first, then voice packages</p>
        <p>• Restart the application after installation</p>
        
        <h3>Option 2: Windows Built-in Voices</h3>
        <p><b>Step 1:</b> Open Windows Settings</p>
        <p><b>Step 2:</b> Go to Time & Language → Speech</p>
        <p><b>Step 3:</b> Click "Add voices" under Speech section</p>
        <p><b>Step 4:</b> Download additional English voices:</p>
        <ul>
        <li>English (United States) - Jenny, Tony</li>
        <li>English (United Kingdom) - Maisie, Ryan</li>
        <li>English (Australia) - Natasha, William</li>
        </ul>
        
        <p><b>Note:</b> After installing new voices, restart the application to detect them.</p>
        """)
        
        layout.addWidget(help_text)
        
        # Buttons
        button_layout = QHBoxLayout()
        
        open_link_btn = QPushButton("Open Download Page")
        open_link_btn.clicked.connect(lambda: self.open_voice_download_page())
        button_layout.addWidget(open_link_btn)
        
        button_layout.addStretch()
        
        close_btn = QPushButton("Close")
        close_btn.clicked.connect(dialog.accept)
        button_layout.addWidget(close_btn)
        
        layout.addLayout(button_layout)
        dialog.exec()
    
    def open_voice_download_page(self):
        """Open the Microsoft Speech Platform download page"""
        import webbrowser
        webbrowser.open("https://www.microsoft.com/en-us/download/details.aspx?id=27224")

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
            quality = settings['quality'].title()
            index = self.quality_combo.findText(quality)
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
        
        # Set voice settings
        if 'voice' in settings:
            voice = settings['voice']
            index = self.voice_combo.findText(voice)
            if index >= 0:
                self.voice_combo.setCurrentIndex(index)
            elif self.voice_combo.count() > 0:
                self.voice_combo.setCurrentIndex(0)
        
        if 'speed' in settings:
            self.speed_spin.setValue(settings['speed'])
            
        if 'pitch' in settings:
            self.pitch_spin.setValue(settings['pitch'])
        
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
            self.output_folder_edit.setText(settings['output_folder'])
            
        if 'format' in settings:
            format_name = settings['format']
            index = self.format_combo.findText(format_name)
            if index >= 0:
                self.format_combo.setCurrentIndex(index)

    def reset_settings(self):
        """Reset to default settings"""

        self.transition_combo.setCurrentIndex(0)
        self.transition_duration_spin.setValue(0.3)
        self.format_combo.setCurrentIndex(0)
        self.width_spin.setValue(1080)
        self.height_spin.setValue(1920)
        self.fps_spin.setValue(30)
        self.quality_combo.setCurrentIndex(2)  # High
        self.bg_combo.setCurrentIndex(0)
        self.padding_spin.setValue(10)
        self.voice_combo.setCurrentIndex(0)  # Google US English (Male)
        self.speed_spin.setValue(0.7)
        self.pitch_spin.setValue(0.0)
        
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
        self.apply_combo_box_styling(self.voice_combo)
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
