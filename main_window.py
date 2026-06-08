"""
Main Window for Desktop Video Uploader Application
"""

import sys
import os
import json
import subprocess
import platform
import math
from datetime import datetime
from PyQt6.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
                             QPushButton, QLabel, QScrollArea, QFrame, QGroupBox,
                             QProgressBar, QStatusBar, QSplitter, QSizePolicy, QComboBox, QApplication, QTabWidget,
                             QLineEdit, QTextEdit, QMessageBox)
from PyQt6.QtCore import Qt, pyqtSignal, QThread
from PyQt6.QtGui import QIcon, QFont

# Local imports
from image_group_widget import ImageGroupWidget
from settings_widget import SettingsWidget
from preview_widget import PreviewWidget
from video_processor_main import VideoProcessor
from video_editor_tab import VideoEditorTab
from load_story_tab import LoadStoryTab
from description_tab import DescriptionTab
from video_formats import VideoFormatManager

class VideoGenerationThread(QThread):
    """Thread for video generation to prevent UI freezing"""
    progress_updated = pyqtSignal(int)
    finished = pyqtSignal(bool, str)
    
    def __init__(self, groups_data, settings, output_path):
        super().__init__()
        self.groups_data = groups_data
        self.settings = settings
        self.output_path = output_path
        
    def run(self):
        try:
            processor = VideoProcessor()
            success = processor.create_video(
                self.groups_data, 
                self.settings, 
                self.output_path,
                progress_callback=lambda p: self.progress_updated.emit(p)
            )
            self.finished.emit(success, "Video generated successfully!" if success else "Failed to generate video")
        except Exception as e:
            self.finished.emit(False, f"Error: {str(e)}")

class MainWindow(QMainWindow):
    """Main application window"""

    def __init__(self):
        super().__init__()
        print("DEBUG: MainWindow.__init__() called - creating new window instance")
        self.groups_data = []
        self.active_group_index = -1
        self.preview_widget = None
        self.settings_widget = None
        self.settings_file = "app_settings.json"
        self.video_format_manager = VideoFormatManager()
        self.setup_ui()
        self.load_settings()
        print("DEBUG: MainWindow.__init__() completed")
        
    def closeEvent(self, event):
        """Handle application close event"""
        if hasattr(self, 'video_editor_tab') and not self.video_editor_tab.confirm_close():
            event.ignore()
            return
        try:
            self.save_settings()
            print("DEBUG: Settings saved on application close")
            
            # Clean up WAV files in output folder
            self.cleanup_wav_files()
            
        except Exception as e:
            print(f"DEBUG: Error during application close: {e}")
        event.accept()
        
    def on_resize(self, event):
        """Handle window resize events for debugging"""
        size = self.size()
        print(f"DEBUG: Window resized to: {size.width()}x{size.height()}")
        event.accept()
        
    def save_settings(self):
        """Save application settings to file"""
        try:
            settings_data = {}
            
            # Load existing settings to preserve Azure credentials
            existing_azure_credentials = {}
            if os.path.exists(self.settings_file):
                try:
                    with open(self.settings_file, 'r', encoding='utf-8') as f:
                        existing_data = json.load(f)
                        if 'app_settings' in existing_data:
                            if 'azure_tts' in existing_data['app_settings']:
                                existing_azure_credentials = existing_data['app_settings']['azure_tts']
                except:
                    pass  # If we can't read existing file, continue with empty credentials
            
            # Save settings widget data if it exists
            if self.settings_widget:
                settings_data['app_settings'] = self.settings_widget.get_settings()
                
                # Update folder settings in app_settings
                if hasattr(self, 'folder_settings'):
                    if 'folders' not in settings_data['app_settings']:
                        settings_data['app_settings']['folders'] = {}
                    settings_data['app_settings']['folders'].update(self.folder_settings)
                
                # Preserve Azure TTS credentials
                settings_data['app_settings']['azure_tts'] = existing_azure_credentials
            
            # Save last used output folder
            if hasattr(self, 'last_output_folder'):
                settings_data['last_output_folder'] = self.last_output_folder
            
            # Save to file
            with open(self.settings_file, 'w', encoding='utf-8') as f:
                json.dump(settings_data, f, indent=2, ensure_ascii=False)
                
            print(f"DEBUG: Settings saved to {self.settings_file}")
        except Exception as e:
            print(f"DEBUG: Error saving settings: {e}")
    
    def load_settings(self):
        """Load application settings from file"""
        try:
            if os.path.exists(self.settings_file):
                with open(self.settings_file, 'r', encoding='utf-8') as f:
                    settings_data = json.load(f)
                
                # Load last used output folder
                if 'last_output_folder' in settings_data:
                    self.last_output_folder = settings_data['last_output_folder']
                    print(f"DEBUG: Loaded last output folder: {self.last_output_folder}")
                else:
                    self.last_output_folder = "output"
                
                # Load folder settings
                if 'app_settings' in settings_data and 'folders' in settings_data['app_settings']:
                    self.folder_settings = settings_data['app_settings']['folders']
                    print(f"DEBUG: Loaded folder settings: {self.folder_settings}")
                else:
                    # Default folder settings
                    self.folder_settings = {
                        'drafts': 'drafts',
                        'wav_files': 'output',
                        'last_video_output': self.last_output_folder
                    }
                    print("DEBUG: Using default folder settings")
                
                # Load settings widget data if it exists
                if 'app_settings' in settings_data and self.settings_widget:
                    self.settings_widget.set_settings(settings_data['app_settings'])
                    
                # Load Azure TTS credentials if available
                if 'app_settings' in settings_data and 'azure_tts' in settings_data['app_settings']:
                    azure_settings = settings_data['app_settings']['azure_tts']
                    if azure_settings.get('api_key') and azure_settings.get('region'):
                        try:
                            from tts_engines import tts_manager
                            tts_manager.set_azure_credentials(azure_settings['api_key'], azure_settings['region'])
                            print(f"DEBUG: Azure TTS credentials loaded from settings")
                        except Exception as e:
                            print(f"DEBUG: Error loading Azure TTS credentials: {e}")
                

                    
                print(f"DEBUG: Settings loaded from {self.settings_file}")
            else:
                self.last_output_folder = "output"
                self.folder_settings = {
                    'drafts': 'drafts',
                    'wav_files': 'output',
                    'last_video_output': 'output'
                }
                print("DEBUG: No settings file found, using defaults")
        except Exception as e:
            print(f"DEBUG: Error loading settings: {e}")
            self.last_output_folder = "output"
            self.folder_settings = {
                'drafts': 'drafts',
                'wav_files': 'output',
                'last_video_output': 'output'
            }
    
    def get_drafts_folder(self):
        """Get the drafts folder path"""
        if hasattr(self, 'folder_settings') and 'drafts' in self.folder_settings:
            return self.folder_settings['drafts']
        return 'drafts'
    
    def get_wav_files_folder(self):
        """Get the wav files folder path"""
        if hasattr(self, 'folder_settings') and 'wav_files' in self.folder_settings:
            return self.folder_settings['wav_files']
        return 'output'
    
    def get_last_video_output_folder(self):
        """Get the last video output folder path"""
        if hasattr(self, 'folder_settings') and 'last_video_output' in self.folder_settings:
            return self.folder_settings['last_video_output']
        return getattr(self, 'last_output_folder', 'output')
    
    def cleanup_wav_files(self):
        """Clean up WAV files in the output folder when closing the app"""
        try:
            output_folder = self.get_wav_files_folder()
            if os.path.exists(output_folder):
                wav_files_deleted = 0
                for filename in os.listdir(output_folder):
                    if filename.lower().endswith('.wav'):
                        file_path = os.path.join(output_folder, filename)
                        try:
                            os.remove(file_path)
                            wav_files_deleted += 1
                            print(f"DEBUG: Deleted WAV file: {filename}")
                        except Exception as e:
                            print(f"DEBUG: Error deleting WAV file {filename}: {e}")
                
                if wav_files_deleted > 0:
                    print(f"DEBUG: Cleaned up {wav_files_deleted} WAV files from output folder")
                else:
                    print("DEBUG: No WAV files found to clean up")
            else:
                print("DEBUG: Output folder does not exist, skipping WAV cleanup")
        except Exception as e:
            print(f"DEBUG: Error during WAV file cleanup: {e}")
    
    def update_last_video_output_folder(self, folder_path):
        """Update the last video output folder and save settings"""
        if hasattr(self, 'folder_settings'):
            self.folder_settings['last_video_output'] = folder_path
        self.last_output_folder = folder_path
        self.save_settings()
        
    def setup_ui(self):
        """Setup the main window UI"""
        self.setWindowTitle("Image to Video For Social Media Maker")
        self.resize(1280, 820)
        self.setMinimumSize(880, 640)
        
        # Create central widget with background color
        central_widget = QWidget()
        central_widget.setStyleSheet("""
            QWidget {
                background-color: #f0f0f0;  /* Light gray background */
            }
        """)
        self.setCentralWidget(central_widget)
        
        # Create main layout
        main_layout = QVBoxLayout(central_widget)
        
        # Create tab widget
        self.tab_widget = QTabWidget()
        main_layout.addWidget(self.tab_widget)
        
        # Create tabs using separate classes
        self.video_editor_tab = VideoEditorTab(self)
        self.tab_widget.addTab(self.video_editor_tab, "Video Editor")
        
        self.settings_widget = SettingsWidget()
        self.tab_widget.addTab(self.settings_widget, "Settings")
        
        self.load_story_tab = LoadStoryTab(self)
        self.tab_widget.addTab(self.load_story_tab, "Load Story")
        
        self.description_tab = DescriptionTab(self)
        self.tab_widget.addTab(self.description_tab, "Description")
        
        # Create status bar
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("Ready")
        
        # Connect status bar to video editor tab
        self.video_editor_tab.status_bar = self.status_bar
        
    def create_left_panel(self):
        """Create the left panel for image group items"""
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(5, 5, 5, 5)
        layout.setSpacing(5)
        
        # Title
        title = QLabel("Image group items")
        title.setStyleSheet("font-weight: bold; font-size: 14px; margin-bottom: 10px;")
        layout.addWidget(title)
        
        # Group selection dropdown and New Group button
        group_selection_layout = QHBoxLayout()
        group_label = QLabel("Select Group:")
        group_label.setStyleSheet("font-weight: bold; font-size: 12px;")
        group_selection_layout.addWidget(group_label)
        
        # Previous group button
        self.prev_group_btn = QPushButton("<<")
        self.prev_group_btn.setStyleSheet("""
            QPushButton {
                background-color: #666;
                color: white;
                border: none;
                padding: 5px 8px;
                border-radius: 4px;
                font-size: 11px;
                font-weight: bold;
                min-width: 30px;
            }
            QPushButton:hover {
                background-color: #555;
            }
            QPushButton:disabled {
                background-color: #cccccc;
                color: #666666;
            }
        """)
        self.prev_group_btn.clicked.connect(self.previous_group)
        group_selection_layout.addWidget(self.prev_group_btn)
        
        self.group_dropdown = QComboBox()
        self.group_dropdown.setStyleSheet("""
            QComboBox {
                border: 1px solid #ccc;
                border-radius: 4px;
                padding: 5px 10px;
                font-size: 12px;
                min-width: 120px;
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
        """)
        self.group_dropdown.currentIndexChanged.connect(self.on_group_dropdown_changed)
        group_selection_layout.addWidget(self.group_dropdown)
        
        # Next group button
        self.next_group_btn = QPushButton(">>")
        self.next_group_btn.setStyleSheet("""
            QPushButton {
                background-color: #666;
                color: white;
                border: none;
                padding: 5px 8px;
                border-radius: 4px;
                font-size: 11px;
                font-weight: bold;
                min-width: 30px;
            }
            QPushButton:hover {
                background-color: #555;
            }
            QPushButton:disabled {
                background-color: #cccccc;
                color: #666666;
            }
        """)
        self.next_group_btn.clicked.connect(self.next_group)
        group_selection_layout.addWidget(self.next_group_btn)
        
        # New Group button
        self.new_group_btn = QPushButton("New Group")
        self.new_group_btn.setStyleSheet("""
            QPushButton {
                background-color: #2196F3;
                color: white;
                border: none;
                padding: 5px 10px;
                border-radius: 4px;
                font-size: 11px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #1976D2;
            }
            QPushButton:disabled {
                background-color: #cccccc;
                color: #666666;
            }
        """)
        self.new_group_btn.clicked.connect(self.create_new_group)
        self.new_group_btn.setEnabled(False)  # Initially disabled
        group_selection_layout.addWidget(self.new_group_btn)
        
        group_selection_layout.addStretch()
        layout.addLayout(group_selection_layout)
        
        # Current group widget container
        self.current_group_container = QWidget()
        self.current_group_layout = QVBoxLayout(self.current_group_container)
        self.current_group_layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.current_group_container)
        
        # Set size policy to expand vertically
        panel.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Expanding)
        
        # Ensure the left panel has a fixed width to maintain layout balance
        panel.setMinimumWidth(500)  # Increase width to accommodate all controls
        panel.setMaximumWidth(500)  # Fixed width to prevent resizing
        
        return panel
        
    def create_right_panel(self):
        """Create the right panel for preview"""
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(5, 5, 5, 5)
        layout.setSpacing(5)
        
        # Title
        title = QLabel("Preview Pane")
        title.setStyleSheet("font-weight: bold; font-size: 14px; margin-bottom: 10px;")
        layout.addWidget(title)
        
        # Preview widget with fixed aspect ratio
        self.preview_widget = PreviewWidget()
        
        # Set size policy to maintain aspect ratio and expand vertically
        self.preview_widget.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        
        layout.addWidget(self.preview_widget)
        
        # Ensure the right panel has enough width for the preview pane
        panel.setMinimumWidth(420)  # Preview pane width (400) + margins
        panel.setMaximumWidth(420)  # Fixed width to prevent resizing
        
        return panel
        
    def create_bottom_controls(self):
        """Create bottom control buttons"""
        panel = QWidget()
        layout = QHBoxLayout(panel)
        
        # Save Group button
        self.save_group_btn = QPushButton("Save Group")
        self.save_group_btn.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50;
                color: white;
                border: none;
                padding: 10px 20px;
                border-radius: 5px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #45a049;
            }
            QPushButton:disabled {
                background-color: #cccccc;
                color: #666666;
            }
        """)
        self.save_group_btn.clicked.connect(self.save_current_group)
        self.save_group_btn.setEnabled(False)  # Initially disabled
        layout.addWidget(self.save_group_btn)
        
        # Delete button
        self.delete_btn = QPushButton("Delete")
        self.delete_btn.setStyleSheet("""
            QPushButton {
                background-color: #f44336;
                color: white;
                border: none;
                padding: 10px 20px;
                border-radius: 5px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #da190b;
            }
        """)
        self.delete_btn.clicked.connect(self.delete_current_group)
        layout.addWidget(self.delete_btn)
        

        
        # Save Draft button
        self.save_draft_btn = QPushButton("Save Draft")
        self.save_draft_btn.setStyleSheet("""
            QPushButton {
                background-color: #2196F3;
                color: white;
                border: none;
                padding: 10px 20px;
                border-radius: 5px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #1976D2;
            }
            QPushButton:disabled {
                background-color: #cccccc;
                color: #666666;
            }
        """)
        self.save_draft_btn.clicked.connect(self.save_draft)
        self.save_draft_btn.setEnabled(False)  # Initially disabled
        layout.addWidget(self.save_draft_btn)
        
        # Load Draft button
        self.load_draft_btn = QPushButton("Load Draft")
        self.load_draft_btn.setStyleSheet("""
            QPushButton {
                background-color: #9C27B0;
                color: white;
                border: none;
                padding: 10px 20px;
                border-radius: 5px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #7B1FA2;
            }
            QPushButton:disabled {
                background-color: #cccccc;
                color: #666666;
            }
        """)
        self.load_draft_btn.clicked.connect(self.load_draft)
        layout.addWidget(self.load_draft_btn)
        
        # Generate Video button
        self.generate_btn = QPushButton("Generate Video")
        self.generate_btn.setStyleSheet("""
            QPushButton {
                background-color: #FF9800;
                color: white;
                border: none;
                padding: 10px 20px;
                border-radius: 5px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #F57C00;
            }
        """)
        self.generate_btn.clicked.connect(self.show_video_settings)
        layout.addWidget(self.generate_btn)
        

        
        layout.addStretch()  # Add stretch to push buttons to the left
        
        return panel
        
    def create_main_content_tab(self):
        """Create the main content tab with left and right panels"""
        tab = QWidget()
        layout = QHBoxLayout(tab)
        layout.setSpacing(10)
        
        # Create left panel for image group items
        left_panel = self.create_left_panel()
        
        # Create right panel for preview
        right_panel = self.create_right_panel()
        
        # Add panels to horizontal layout with specific proportions
        # Left panel: ~500px, Right panel: ~400px (preview pane width)
        layout.addWidget(left_panel, 5)  # 5 parts width for left panel
        layout.addWidget(right_panel, 4)  # 4 parts width for right panel
        
        # Ensure both panels have the same height
        left_panel.setMinimumHeight(600)  # Set minimum height for left panel
        right_panel.setMinimumHeight(600)  # Set minimum height for right panel
        
        return tab
        
    def create_settings_tab(self):
        """Create the settings tab"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(10)
        
        # Create settings widget if not exists
        if not self.settings_widget:
            self.settings_widget = SettingsWidget()
            # Connect settings widget to save function
            self.settings_widget.settings_changed.connect(self.save_settings)
        
        # Add settings widget to tab
        layout.addWidget(self.settings_widget)
        
        # Add stretch to push settings to top
        layout.addStretch()
        
        return tab
        
    def create_load_story_tab(self):
        """Create the load story tab for importing image folders"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(20)
        
        # Title
        title = QLabel("Load Story from Image Folder")
        title.setStyleSheet("font-size: 18px; font-weight: bold; margin-bottom: 10px;")
        layout.addWidget(title)
        
        # Instructions
        instructions = QLabel(
            "Select a folder containing numbered images to automatically create a draft.\n"
            "Images should be named like: a1.png, a2.png, b1.png, b2.png, etc.\n"
            "Where 'a' represents Group 1, 'b' represents Group 2, and so on."
        )
        instructions.setStyleSheet("font-size: 12px; color: #666; margin-bottom: 20px;")
        instructions.setWordWrap(True)
        layout.addWidget(instructions)
        
        # Folder selection
        folder_group = QGroupBox("Select Image Folder")
        folder_layout = QVBoxLayout(folder_group)
        
        folder_selection_layout = QHBoxLayout()
        self.folder_path_edit = QLineEdit()
        self.folder_path_edit.setPlaceholderText("Click 'Browse' to select folder with numbered images...")
        self.folder_path_edit.setReadOnly(True)
        folder_selection_layout.addWidget(self.folder_path_edit)
        
        browse_folder_btn = QPushButton("Browse")
        browse_folder_btn.clicked.connect(self.browse_image_folder)
        folder_selection_layout.addWidget(browse_folder_btn)
        
        folder_layout.addLayout(folder_selection_layout)
        layout.addWidget(folder_group)
        
        # Draft name
        name_group = QGroupBox("Draft Name")
        name_layout = QVBoxLayout(name_group)
        
        name_layout.addWidget(QLabel("Enter a name for your draft:"))
        self.draft_name_edit = QLineEdit()
        self.draft_name_edit.setPlaceholderText("e.g., My Story, TikTok Video, etc.")
        self.draft_name_edit.textChanged.connect(self.update_create_draft_button)
        name_layout.addWidget(self.draft_name_edit)
        
        layout.addWidget(name_group)
        
        # Preview of detected groups
        self.preview_group = QGroupBox("Detected Groups Preview")
        self.preview_layout = QVBoxLayout(self.preview_group)
        self.preview_text = QTextEdit()
        self.preview_text.setMaximumHeight(200)
        self.preview_text.setReadOnly(True)
        self.preview_layout.addWidget(self.preview_text)
        layout.addWidget(self.preview_group)
        
        # Create draft button
        self.create_draft_btn = QPushButton("Create Draft")
        self.create_draft_btn.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50;
                color: white;
                border: none;
                padding: 12px 24px;
                border-radius: 6px;
                font-size: 14px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #45a049;
            }
            QPushButton:disabled {
                background-color: #cccccc;
                color: #666666;
            }
        """)
        self.create_draft_btn.clicked.connect(self.create_draft_from_folder)
        self.create_draft_btn.setEnabled(False)
        layout.addWidget(self.create_draft_btn)
        
        # Add stretch to push everything to the top
        layout.addStretch()
        
        return tab
        
    def delete_current_group(self):
        """Delete the currently active group"""
        if self.active_group_index >= 0 and self.active_group_index < len(self.groups_data):
            # Remove widget from container
            group_widget = self.groups_data[self.active_group_index]['widget']
            group_widget.setParent(None)
            group_widget.deleteLater()
            
            # Remove from data
            del self.groups_data[self.active_group_index]
            
            # Update dropdown
            self.update_group_dropdown()
            
            # Update active group index
            if self.groups_data:
                self.active_group_index = min(self.active_group_index, len(self.groups_data) - 1)
                self.set_active_group(self.active_group_index)
            else:
                self.active_group_index = -1
                self.preview_widget.update_preview([], -1)
            
            self.status_bar.showMessage(f"Group deleted. You now have {len(self.groups_data)} group(s).")
            
            # Validate buttons to update Save Draft state
            self.validate_buttons()
        
    def initialize_first_group(self):
        """Initialize the first image group"""
        # Create the first group widget
        group_widget = ImageGroupWidget(1, parent=self.current_group_container)
        group_widget.data_changed.connect(self.on_group_data_changed)
        group_widget.image_selected.connect(self.on_image_selected)
        group_widget.font_changed.connect(self.on_font_changed)
        
        # Add to groups data
        self.groups_data.append({
            'widget': group_widget,
            'images': [],
            'text': '',
            'font': 'Arial',  # Default font
            'font_size': 80,  # Default font size (increased for better readability)
            'line_spacing': 1.2  # Default line spacing
        })
        
        # Set as active group
        self.active_group_index = 0
        
        # Add widget to layout
        self.current_group_layout.addWidget(group_widget)
        
        # Update dropdown
        self.update_group_dropdown()
        
        # Update status
        self.status_bar.showMessage("Image group 1 created! Add images and text.")
        
        # Validate buttons to enable Save Draft
        self.validate_buttons()
        
    def create_new_group(self, is_first_group=False):
        """Save current group and create a new one"""
        if self.active_group_index >= 0 and self.active_group_index < len(self.groups_data):
            # Step 1: Save current group data first
            self.save_current_group_data()
        
        # Step 2: Calculate the next group number
        next_group_number = len(self.groups_data) + 1
        
        # Step 3: Create new group widget
        group_widget = ImageGroupWidget(next_group_number, parent=self.current_group_container)
        group_widget.data_changed.connect(self.on_group_data_changed)
        group_widget.image_selected.connect(self.on_image_selected)
        group_widget.font_changed.connect(self.on_font_changed)
        
        # Step 4: Add to groups data
        self.groups_data.append({
            'widget': group_widget,
            'images': [],
            'text': '',
            'font': 'Arial',  # Default font
            'font_size': 80,  # Default font size (increased for better readability)
            'line_spacing': 1.2  # Default line spacing
        })
        
        # Step 5: Update dropdown
        self.update_group_dropdown()
        
        # Step 6: Select the new group
        new_group_index = len(self.groups_data) - 1
        self.set_active_group(new_group_index)
        
        # Step 7: Update status
        self.status_bar.showMessage(f"Group {next_group_number - 1} saved. New group {next_group_number} created! Add images and text.")
        
        # Validate buttons to enable Save Draft
        self.validate_buttons()
            
    def save_current_group_data(self):
        """Save the current group's data (images, text, font settings)"""
        if self.active_group_index >= 0 and self.active_group_index < len(self.groups_data):
            # Get current widget data
            current_widget = self.groups_data[self.active_group_index]['widget']
            widget_data = current_widget.get_group_data()
            
            # Update the groups_data with current widget data
            self.groups_data[self.active_group_index].update(widget_data)
            
            print(f"DEBUG: Saved group {self.active_group_index + 1} data: {widget_data}")
        
    def save_current_group(self):
        """Save the currently active group"""
        if self.active_group_index >= 0 and self.active_group_index < len(self.groups_data):
            # Update groups data from the widget
            self.update_preview()
            
            # Show flash alert
            self.show_save_alert()
            
            self.status_bar.showMessage(f"Group {self.active_group_index + 1} saved successfully!")
            
    def show_save_alert(self):
        """Show a flash alert when group is saved"""
        from PyQt6.QtWidgets import QMessageBox
        from PyQt6.QtCore import QTimer
        
        # Create a temporary message box
        msg_box = QMessageBox(self)
        msg_box.setWindowTitle("Desktop Video App - Saved!")
        msg_box.setText("Group saved successfully!")
        msg_box.setIcon(QMessageBox.Icon.Information)
        msg_box.setStandardButtons(QMessageBox.StandardButton.Ok)  # Add OK button
        
        # Style the message box
        msg_box.setStyleSheet("""
            QMessageBox {
                background-color: #4CAF50;
                color: white;
                border: 2px solid #45a049;
                border-radius: 10px;
                font-weight: bold;
                font-size: 14px;
            }
            QMessageBox QLabel {
                color: white;
                font-weight: bold;
                font-size: 14px;
            }
            QMessageBox QPushButton {
                background-color: #45a049;
                color: white;
                border: 1px solid #2E7D32;
                border-radius: 5px;
                padding: 8px 16px;
                font-weight: bold;
            }
            QMessageBox QPushButton:hover {
                background-color: #2E7D32;
            }
        """)
        
        # Show the message box
        msg_box.show()
        
        # Auto-close after 3 seconds if user doesn't click OK
        QTimer.singleShot(3000, msg_box.close)
        
    def save_draft(self):
        """Save all groups as a draft using proper file dialog"""
        try:
            from PyQt6.QtWidgets import QFileDialog, QMessageBox
            
            # Save current group data first
            if self.active_group_index >= 0 and self.active_group_index < len(self.groups_data):
                self.save_current_group_data()
            
            # Collect all groups data
            draft_data = []
            for i, group_data in enumerate(self.groups_data):
                widget = group_data.get('widget')
                if widget:
                    # Get the latest data from the widget
                    widget_data = widget.get_group_data()
                    draft_data.append({
                        'group_number': i + 1,
                        'images': widget_data.get('images', []),
                        'text': widget_data.get('text', ''),
                        'font': widget_data.get('font', 'Arial'),
                        'font_size': widget_data.get('font_size', 80),
                        'line_spacing': widget_data.get('line_spacing', 1.2)
                    })
            
            # Set up file dialog
            file_dialog = QFileDialog(self)
            file_dialog.setWindowTitle("Save Draft")
            file_dialog.setNameFilter("Draft Files (*.json)")
            file_dialog.setFileMode(QFileDialog.FileMode.AnyFile)
            file_dialog.setAcceptMode(QFileDialog.AcceptMode.AcceptSave)
            
            # Set default filename
            default_name = f"Draft_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            file_dialog.selectFile(default_name)
            
            # Set directory to drafts folder
            drafts_dir = os.path.abspath(self.get_drafts_folder())
            print(f"DEBUG: Save draft - Drafts directory path: {drafts_dir}")
            if not os.path.exists(drafts_dir):
                os.makedirs(drafts_dir)
                print(f"DEBUG: Save draft - Created drafts directory: {drafts_dir}")
            file_dialog.setDirectory(drafts_dir)
            
            # Show dialog and get selected file
            if file_dialog.exec() == QFileDialog.DialogCode.Accepted:
                selected_files = file_dialog.selectedFiles()
                if selected_files:
                    draft_file = selected_files[0]
                    
                    # Ensure the file has .json extension
                    if not draft_file.endswith('.json'):
                        draft_file += '.json'
                    
                    # Save the draft
            with open(draft_file, 'w', encoding='utf-8') as f:
                json.dump(draft_data, f, indent=2, ensure_ascii=False)
            
            # Show success message
            self.show_draft_saved_alert()
            self.status_bar.showMessage(f"Draft saved successfully! {len(draft_data)} groups saved to {draft_file}")
            
        except Exception as e:
            # Show error message
            from PyQt6.QtWidgets import QMessageBox
            error_msg = QMessageBox(self)
            error_msg.setWindowTitle("Error")
            error_msg.setText(f"Failed to save draft: {str(e)}")
            error_msg.setIcon(QMessageBox.Icon.Critical)
            error_msg.exec()
            self.status_bar.showMessage(f"Error saving draft: {str(e)}")
    
    def show_draft_saved_alert(self):
        """Show a flash alert when draft is saved"""
        from PyQt6.QtWidgets import QMessageBox
        from PyQt6.QtCore import QTimer
        
        # Create a temporary message box
        msg_box = QMessageBox(self)
        msg_box.setWindowTitle("Desktop Video App - Draft Saved!")
        msg_box.setText("Draft saved successfully!")
        msg_box.setIcon(QMessageBox.Icon.Information)
        msg_box.setStandardButtons(QMessageBox.StandardButton.Ok)
        
        # Style the message box
        msg_box.setStyleSheet("""
            QMessageBox {
                background-color: #2196F3;
                color: white;
                border: none;
                border-radius: 10px;
                padding: 20px;
            }
            QMessageBox QLabel {
                color: white;
                font-size: 14px;
                font-weight: bold;
            }
            QMessageBox QPushButton {
                background-color: white;
                color: #2196F3;
                border: none;
                padding: 8px 16px;
                border-radius: 5px;
                font-weight: bold;
                min-width: 80px;
            }
            QMessageBox QPushButton:hover {
                background-color: #f0f0f0;
            }
        """)
        
        # Auto-close after 2 seconds
        timer = QTimer()
        timer.timeout.connect(msg_box.close)
        timer.start(2000)
        
        # Show the message box
        msg_box.show()
        
    def _create_readable_message_box(self, title, text, icon=QMessageBox.Icon.Information, buttons=QMessageBox.StandardButton.Ok):
        """Create a QMessageBox with readable styling"""
        from PyQt6.QtWidgets import QMessageBox
        msg_box = QMessageBox(self)
        msg_box.setWindowTitle(title)
        msg_box.setText(text)
        msg_box.setIcon(icon)
        msg_box.setStandardButtons(buttons)
        
        # Apply readable styling with better contrast
        msg_box.setStyleSheet("""
            QMessageBox {
                background-color: #f8f9fa;
                color: #212529;
                border: 2px solid #dee2e6;
                border-radius: 8px;
                font-size: 12px;
            }
            QMessageBox QLabel {
                color: #212529;
                font-size: 12px;
                padding: 10px;
                font-weight: normal;
            }
            QMessageBox QPushButton {
                background-color: #0078d4;
                color: white;
                border: 1px solid #005a9e;
                padding: 8px 16px;
                border-radius: 4px;
                font-size: 12px;
                font-weight: bold;
                min-width: 80px;
            }
            QMessageBox QPushButton:hover {
                background-color: #106ebe;
                border: 1px solid #005a9e;
            }
            QMessageBox QPushButton:pressed {
                background-color: #005a9e;
                border: 1px solid #004578;
            }
        """)
        
        return msg_box
        
    def load_draft(self):
        """Load a draft from file using proper file dialog"""
        print("DEBUG: load_draft() method called")
        try:
            from PyQt6.QtWidgets import QFileDialog, QMessageBox
            print("DEBUG: QFileDialog and QMessageBox imported successfully")
            
            # Set up file dialog
            print("DEBUG: Creating QFileDialog instance")
            file_dialog = QFileDialog(self)
            print("DEBUG: QFileDialog created successfully")
            file_dialog.setWindowTitle("Select Draft to Load")
            file_dialog.setNameFilter("All Files (*);;Draft Files (*.json)")
            file_dialog.setFileMode(QFileDialog.FileMode.ExistingFile)
            print("DEBUG: File dialog configured")
            
            # Set directory to drafts folder
            print("DEBUG: Setting up drafts directory")
            drafts_dir = os.path.abspath(self.get_drafts_folder())
            print(f"DEBUG: Drafts directory path: {drafts_dir}")
            print(f"DEBUG: Current working directory: {os.getcwd()}")
            print(f"DEBUG: os.path.exists(drafts_dir): {os.path.exists(drafts_dir)}")
            
            if not os.path.exists(drafts_dir):
                print("DEBUG: Drafts directory does not exist, creating it")
                os.makedirs(drafts_dir)
                print(f"DEBUG: Created drafts directory: {drafts_dir}")
            else:
                print("DEBUG: Drafts directory already exists")
            
            # List contents of drafts directory
            try:
                draft_files = os.listdir(drafts_dir)
                print(f"DEBUG: Draft files in directory: {draft_files}")
            except Exception as e:
                print(f"DEBUG: Error listing drafts directory: {e}")
            
            # Try using getOpenFileName instead of setDirectory
            print("DEBUG: Importing QDir")
            from PyQt6.QtCore import QDir
            print("DEBUG: Creating QDir instance")
            qdir = QDir(drafts_dir)
            print(f"DEBUG: QDir path: {qdir.absolutePath()}")
            print(f"DEBUG: QDir exists: {qdir.exists()}")
            print(f"DEBUG: QDir is readable: {qdir.isReadable()}")
            print(f"DEBUG: QDir is absolute: {qdir.isAbsolute()}")
            print(f"DEBUG: QDir canonical path: {qdir.canonicalPath()}")
            
            # Use getOpenFileName which is more reliable
            print("DEBUG: Calling QFileDialog.getOpenFileName")
            print(f"DEBUG: Parent widget: {self}")
            print(f"DEBUG: Title: Select Draft to Load")
            print(f"DEBUG: Directory: {drafts_dir}")
            print(f"DEBUG: Filter: All Files (*);;Draft Files (*.json)")
            
            file_path, _ = QFileDialog.getOpenFileName(
                self,
                "Select Draft to Load",
                drafts_dir,
                "All Files (*);;Draft Files (*.json)"
            )
            
            print(f"DEBUG: getOpenFileName returned: file_path='{file_path}'")
            if file_path:
                print(f"DEBUG: Selected file path: {file_path}")
                print(f"DEBUG: File exists: {os.path.exists(file_path)}")
                print(f"DEBUG: File is file: {os.path.isfile(file_path)}")
                print(f"DEBUG: File size: {os.path.getsize(file_path) if os.path.exists(file_path) else 'N/A'}")
                print("DEBUG: Calling load_draft_file")
                self.load_draft_file(file_path)
            else:
                print("DEBUG: No file selected (file_path is empty or None)")
            
                    
        except Exception as e:
            print(f"DEBUG: Exception in load_draft: {e}")
            print(f"DEBUG: Exception type: {type(e)}")
            import traceback
            print(f"DEBUG: Traceback: {traceback.format_exc()}")
            self._create_readable_message_box("Error", f"Failed to load draft: {str(e)}", QMessageBox.Icon.Critical)
    
    def load_draft_file(self, file_path):
        """Load a specific draft file"""
        try:
            print(f"DEBUG: Loading draft file: {file_path}")
            print(f"DEBUG: File size: {os.path.getsize(file_path)} bytes")
            
            # Load and parse the draft file
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
                print(f"DEBUG: File content preview: {content[:200]}...")
                draft_data = json.loads(content)
            
            print(f"DEBUG: Draft data keys: {list(draft_data.keys()) if isinstance(draft_data, dict) else 'Not a dict'}")
            
            if not draft_data:
                from PyQt6.QtWidgets import QMessageBox
                msg_box = QMessageBox(self)
                msg_box.setWindowTitle("Warning")
                msg_box.setText("Selected file contains no draft data.")
                msg_box.setIcon(QMessageBox.Icon.Warning)
                msg_box.setStandardButtons(QMessageBox.StandardButton.Ok)
                msg_box.setStyleSheet("""
                    QMessageBox {
                        background-color: #f8f9fa;
                        color: #212529;
                        border: 2px solid #dee2e6;
                        border-radius: 8px;
                        font-size: 12px;
                    }
                    QMessageBox QLabel {
                        color: #212529;
                        font-size: 12px;
                        padding: 10px;
                        font-weight: normal;
                    }
                    QMessageBox QPushButton {
                        background-color: #0078d4;
                        color: white;
                        border: 1px solid #005a9e;
                        padding: 8px 16px;
                        border-radius: 4px;
                        font-size: 12px;
                        font-weight: bold;
                        min-width: 80px;
                    }
                    QMessageBox QPushButton:hover {
                        background-color: #106ebe;
                        border: 1px solid #005a9e;
                    }
                    QMessageBox QPushButton:pressed {
                        background-color: #005a9e;
                        border: 1px solid #004578;
                    }
                """)
                msg_box.exec()
                return
            
            # Extract groups from draft data
            if isinstance(draft_data, dict) and 'groups' in draft_data:
                groups = draft_data['groups']
                draft_name = draft_data.get('name', 'Unknown Draft')
                print(f"DEBUG: Found {len(groups)} groups in draft '{draft_name}'")
            else:
                # Legacy format - draft_data is directly the groups list
                groups = draft_data
                draft_name = 'Legacy Draft'
                print(f"DEBUG: Legacy format - found {len(groups)} groups")
            
            if not groups:
                from PyQt6.QtWidgets import QMessageBox
                msg_box = QMessageBox(self)
                msg_box.setWindowTitle("Warning")
                msg_box.setText("Draft contains no groups.")
                msg_box.setIcon(QMessageBox.Icon.Warning)
                msg_box.setStandardButtons(QMessageBox.StandardButton.Ok)
                msg_box.setStyleSheet("""
                    QMessageBox {
                        background-color: #f8f9fa;
                        color: #212529;
                        border: 2px solid #dee2e6;
                        border-radius: 8px;
                        font-size: 12px;
                    }
                    QMessageBox QLabel {
                        color: #212529;
                        font-size: 12px;
                        padding: 10px;
                        font-weight: normal;
                    }
                    QMessageBox QPushButton {
                        background-color: #0078d4;
                        color: white;
                        border: 1px solid #005a9e;
                        padding: 8px 16px;
                        border-radius: 4px;
                        font-size: 12px;
                        font-weight: bold;
                        min-width: 80px;
                    }
                    QMessageBox QPushButton:hover {
                        background-color: #106ebe;
                        border: 1px solid #005a9e;
                    }
                    QMessageBox QPushButton:pressed {
                        background-color: #005a9e;
                        border: 1px solid #004578;
                    }
                """)
                msg_box.exec()
                return
            
            # Confirm before overwriting current work
            from PyQt6.QtWidgets import QMessageBox
            msg_box = QMessageBox(self)
            msg_box.setWindowTitle("Load Draft")
            msg_box.setText(f"This will replace your current work with {len(groups)} groups from '{draft_name}'.\n\nDo you want to continue?")
            msg_box.setStandardButtons(QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
            msg_box.setDefaultButton(QMessageBox.StandardButton.No)
            
            # Apply readable styling with better contrast
            msg_box.setStyleSheet("""
                QMessageBox {
                    background-color: #f8f9fa;
                    color: #212529;
                    border: 2px solid #dee2e6;
                    border-radius: 8px;
                    font-size: 12px;
                }
                QMessageBox QLabel {
                    color: #212529;
                    font-size: 12px;
                    padding: 10px;
                    font-weight: normal;
                }
                QMessageBox QPushButton {
                    background-color: #0078d4;
                    color: white;
                    border: 1px solid #005a9e;
                    padding: 8px 16px;
                    border-radius: 4px;
                    font-size: 12px;
                    font-weight: bold;
                    min-width: 80px;
                }
                QMessageBox QPushButton:hover {
                    background-color: #106ebe;
                    border: 1px solid #005a9e;
                }
                QMessageBox QPushButton:pressed {
                    background-color: #005a9e;
                    border: 1px solid #004578;
                }
            """)
            
            reply = msg_box.exec()
            
            if reply == QMessageBox.StandardButton.No:
                return
            
            # Clear current groups
            self.clear_all_groups()
            
            # Load draft groups
            for i, group_data in enumerate(groups):
                print(f"DEBUG: Loading group {i+1}: {group_data.get('text', 'No text')} with {len(group_data.get('images', []))} images")
                self.load_draft_group(group_data, i + 1)
            
            # Set first group as active
            if self.groups_data:
                self.set_active_group(0)
            
            # Show success message
            self.show_draft_loaded_alert(len(groups))
            self.status_bar.showMessage(f"Draft loaded successfully! {len(groups)} groups restored from {os.path.basename(file_path)}")
            
        except FileNotFoundError:
            self._create_readable_message_box("Error", "Draft file not found.", QMessageBox.Icon.Critical)
        except json.JSONDecodeError:
            self._create_readable_message_box("Error", "Invalid draft file format.", QMessageBox.Icon.Critical)
        except Exception as e:
            self._create_readable_message_box("Error", f"Failed to load draft: {str(e)}", QMessageBox.Icon.Critical)
    
    def clear_all_groups(self):
        """Clear all current groups"""
        # Remove all widgets from container
        while self.current_group_layout.count() > 0:
            item = self.current_group_layout.takeAt(0)
            if item.widget():
                item.widget().setParent(None)
                item.widget().deleteLater()
        
        # Clear groups data
        self.groups_data.clear()
        self.active_group_index = -1
        
        # Update dropdown
        self.update_group_dropdown()
        
        # Clear preview
        if self.preview_widget:
            self.preview_widget.update_preview([], -1)
    
    def load_draft_group(self, group_data, group_number):
        """Load a single group from draft data"""
        try:
            print(f"DEBUG: Creating group widget {group_number}")
            
            # Create new group widget
            group_widget = ImageGroupWidget(group_number, parent=self.current_group_container)
            group_widget.data_changed.connect(self.on_group_data_changed)
            group_widget.image_selected.connect(self.on_image_selected)
            group_widget.font_changed.connect(self.on_font_changed)
            
            print(f"DEBUG: Group widget created successfully")
            
            # Add to groups data
            self.groups_data.append({
                'widget': group_widget,
                'images': group_data.get('images', []),
                'text': group_data.get('text', ''),
                'font': group_data.get('font', 'Arial'),
                'font_size': group_data.get('font_size', 80),
                'line_spacing': group_data.get('line_spacing', 1.2)
            })
            
            print(f"DEBUG: Group data added to groups_data list")
            
            # Load data into widget
            print(f"DEBUG: Setting group data into widget")
            group_widget.set_group_data(group_data)
            
            # Add widget to layout (but don't show yet)
            self.current_group_layout.addWidget(group_widget)
            group_widget.hide()  # Hide until selected
            
            print(f"DEBUG: Group widget added to layout and hidden")
            
            # Update dropdown
            self.update_group_dropdown()
            
            print(f"DEBUG: Group {group_number} loaded successfully")
            
        except Exception as e:
            print(f"DEBUG: ERROR loading group {group_number}: {str(e)}")
            raise
    
    def show_draft_loaded_alert(self, group_count):
        """Show a flash alert when draft is loaded"""
        from PyQt6.QtWidgets import QMessageBox
        from PyQt6.QtCore import QTimer
        
        # Create a temporary message box
        msg_box = QMessageBox(self)
        msg_box.setWindowTitle("Desktop Video App - Draft Loaded!")
        msg_box.setText(f"Draft loaded successfully!\n{group_count} groups restored.")
        msg_box.setIcon(QMessageBox.Icon.Information)
        msg_box.setStandardButtons(QMessageBox.StandardButton.Ok)
        
        # Style the message box with better contrast
        msg_box.setStyleSheet("""
            QMessageBox {
                background-color: #9C27B0;
                color: white;
                border: none;
                border-radius: 10px;
                padding: 20px;
            }
            QMessageBox QLabel {
                color: white;
                font-size: 14px;
                font-weight: bold;
            }
            QMessageBox QPushButton {
                background-color: #E1BEE7;
                color: #4A148C;
                border: 2px solid #7B1FA2;
                padding: 8px 16px;
                border-radius: 5px;
                font-weight: bold;
                min-width: 80px;
            }
            QMessageBox QPushButton:hover {
                background-color: #CE93D8;
                color: #4A148C;
                border: 2px solid #6A1B9A;
            }
            QMessageBox QPushButton:pressed {
                background-color: #BA68C8;
                color: #4A148C;
                border: 2px solid #6A1B9A;
            }
        """)
        
        # Auto-close after 2 seconds
        timer = QTimer()
        timer.timeout.connect(msg_box.close)
        timer.start(2000)
        
        # Show the message box
        msg_box.show()
        
    def update_group_dropdown(self):
        """Update the group dropdown with current groups"""
        self.group_dropdown.clear()
        for i, group_data in enumerate(self.groups_data):
            group_number = i + 1
            self.group_dropdown.addItem(f"Image Group #{group_number}")
        
    def on_group_dropdown_changed(self):
        """Handle when group dropdown selection changes"""
        selected_index = self.group_dropdown.currentIndex()
        if selected_index >= 0 and selected_index < len(self.groups_data):
            self.set_active_group(selected_index)
    
    def previous_group(self):
        """Navigate to the previous group"""
        if self.groups_data and self.active_group_index > 0:
            self.set_active_group(self.active_group_index - 1)
    
    def next_group(self):
        """Navigate to the next group"""
        if self.groups_data and self.active_group_index < len(self.groups_data) - 1:
            self.set_active_group(self.active_group_index + 1)
                
    def set_active_group(self, group_index):
        """Set the currently active group for preview"""
        if group_index >= 0 and group_index < len(self.groups_data):
            self.active_group_index = group_index
            
            # Update dropdown selection
            self.group_dropdown.setCurrentIndex(group_index)
            
            # Clear current group container - properly remove all widgets
            while self.current_group_layout.count() > 0:
                item = self.current_group_layout.takeAt(0)
                if item.widget():
                    item.widget().setParent(None)
                    item.widget().hide()
            
            # Add the selected group widget to the container
            group_widget = self.groups_data[group_index]['widget']
            print(f"DEBUG: Adding group widget {id(group_widget)} to layout")
            print(f"DEBUG: Widget parent before adding: {group_widget.parent()}")
            print(f"DEBUG: Widget is visible before adding: {group_widget.isVisible()}")
            
            self.current_group_layout.addWidget(group_widget)
            
            print(f"DEBUG: Widget parent after adding: {group_widget.parent()}")
            print(f"DEBUG: Widget is visible after adding: {group_widget.isVisible()}")
            
            # Update preview
            self.update_preview()
            
            # Show the widget
            group_widget.show()
            
            # Validate buttons for the new active group
            self.validate_buttons()
        
    def update_preview(self):
        """Update the preview with current groups data"""
        # Collect data from all groups
        for i, group_data in enumerate(self.groups_data):
            widget = group_data.get('widget')
            if widget:
                group_data.update(widget.get_group_data())
                print(f"DEBUG: Group {i} data - font_size: {group_data.get('font_size')}")
        
        # Update preview
        if self.preview_widget:
            self.preview_widget.update_preview(self.groups_data, self.active_group_index)
            

    def show_video_settings(self):
        """Show video generation dialog with progress"""
        try:
            from PyQt6.QtWidgets import QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QProgressBar, QTextEdit, QFrame
            from PyQt6.QtCore import QTimer, QThread, pyqtSignal
            from PyQt6.QtGui import QFont
            
            # Check if we have valid groups to generate video
            if not self.groups_data:
                self._create_readable_message_box("Warning", "No groups available. Please create at least one group with images and text.", QMessageBox.Icon.Warning)
                return
            
            # Validate that at least one group has images and text
            valid_groups = 0
            for group_data in self.groups_data:
                widget = group_data.get('widget')
                if widget and len(widget.images) > 0 and widget.text.strip():
                    valid_groups += 1
            
            if valid_groups == 0:
                self._create_readable_message_box("Warning", "No valid groups found. Please ensure at least one group has images and text.", QMessageBox.Icon.Warning)
                return
            
            # Validate text settings (spelling and overflow)
            text_warnings = []
            for group_data in self.groups_data:
                widget = group_data.get('widget')
                if widget and hasattr(widget, 'validate_text_settings'):
                    is_valid = widget.validate_text_settings()
                    if not is_valid:
                        # Collect warnings from the widget
                        if widget.spelling_errors:
                            text_warnings.append(f"Group {widget.group_number}: Spelling errors found")
                        if widget.text_overflow_warning:
                            text_warnings.append(f"Group {widget.group_number}: Text may overflow video frame")
            
            # Show text validation warnings if any
            if text_warnings:
                warning_message = "Text validation warnings:\n\n" + "\n".join(text_warnings)
                warning_message += "\n\nDo you want to continue with video generation anyway?"
                
                reply = QMessageBox.question(
                    self, 
                    "Text Validation Warnings", 
                    warning_message,
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                    QMessageBox.StandardButton.No
                )
                
                if reply == QMessageBox.StandardButton.No:
                    return
            
            # Create video generation dialog
            dialog = QDialog(self)
            dialog.setWindowTitle("Generating Video")
            dialog.setModal(True)
            dialog.setFixedSize(500, 400)
            dialog.setStyleSheet("""
                QDialog {
                    background-color: #f5f5f5;
                    border: 2px solid #ddd;
                    border-radius: 10px;
                }
            """)
            
            layout = QVBoxLayout(dialog)
            layout.setSpacing(20)
            layout.setContentsMargins(30, 30, 30, 30)
            
            # Title
            title = QLabel("Generating Video...")
            title.setStyleSheet("""
                QLabel {
                    font-size: 18px;
                    font-weight: bold;
                    color: #333;
                    padding: 10px;
                }
            """)
            title.setAlignment(Qt.AlignmentFlag.AlignCenter)
            layout.addWidget(title)
            
            # Progress bar
            progress_bar = QProgressBar()
            progress_bar.setStyleSheet("""
                QProgressBar {
                    border: 2px solid #ccc;
                    border-radius: 5px;
                    text-align: center;
                    font-weight: bold;
                    background-color: #f0f0f0;
                }
                QProgressBar::chunk {
                    background-color: #4CAF50;
                    border-radius: 3px;
                }
            """)
            progress_bar.setMinimum(0)
            progress_bar.setMaximum(100)
            progress_bar.setValue(0)
            layout.addWidget(progress_bar)
            
            # Status label
            status_label = QLabel("Preparing to generate video...")
            status_label.setStyleSheet("""
                QLabel {
                    font-size: 14px;
                    color: #666;
                    padding: 5px;
                }
            """)
            status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            layout.addWidget(status_label)
            
            # Progress log
            log_frame = QFrame()
            log_frame.setStyleSheet("""
                QFrame {
                    border: 1px solid #ccc;
                    border-radius: 5px;
                    background-color: white;
                }
            """)
            log_layout = QVBoxLayout(log_frame)
            
            log_label = QLabel("Progress Log:")
            log_label.setStyleSheet("font-weight: bold; color: #333; margin-bottom: 5px;")
            log_layout.addWidget(log_label)
            
            log_text = QTextEdit()
            log_text.setStyleSheet("""
                QTextEdit {
                    border: none;
                    background-color: #fafafa;
                    font-family: 'Courier New', monospace;
                    font-size: 11px;
                    color: #333;
                }
            """)
            log_text.setMaximumHeight(150)
            log_text.setReadOnly(True)
            log_layout.addWidget(log_text)
            
            layout.addWidget(log_frame)
            
            # Cancel button
            cancel_btn = QPushButton("Cancel")
            cancel_btn.setStyleSheet("""
                QPushButton {
                    background-color: #f44336;
                    color: white;
                    border: none;
                    padding: 10px 20px;
                    border-radius: 5px;
                    font-weight: bold;
                }
                QPushButton:hover {
                    background-color: #d32f2f;
                }
            """)
            layout.addWidget(cancel_btn)
            
            # Video generation thread
            class VideoGenerationWorker(QThread):
                progress_updated = pyqtSignal(int, str)
                finished = pyqtSignal(bool, str)
                request_file_path = pyqtSignal()
                
                def __init__(self, groups_data, settings, voice_config):
                    super().__init__()
                    self.groups_data = groups_data
                    self.settings = settings
                    self.voice_config = voice_config
                    self.is_cancelled = False
                
                def run(self):
                    try:
                        import time
                        # Track generation start time
                        generation_start_time = time.time()
                        
                        # Start at 0% and ask for file path first
                        self.progress_updated.emit(0, "Please select where to save the video...")
                        
                        # Use a custom signal to request file dialog from main thread
                        self.request_file_path.emit()
                        
                        # Wait for the file path to be set (with timeout)
                        timeout_counter = 0
                        while not hasattr(self, 'video_path') or not self.video_path:
                            if self.is_cancelled:
                                return
                            self.msleep(100)
                            timeout_counter += 1
                            if timeout_counter > 300:  # 30 second timeout
                                self.finished.emit(False, "Timeout waiting for file path selection")
                                return
                        
                        video_path = self.video_path
                        self.progress_updated.emit(5, f"Preparing video file: {os.path.basename(video_path)}")
                        
                        # Save current group data first
                        for i, group_data in enumerate(self.groups_data):
                            if self.is_cancelled:
                                return
                            widget = group_data.get('widget')
                            if widget:
                                widget_data = widget.get_group_data()
                                self.groups_data[i].update(widget_data)
                        
                        self.progress_updated.emit(10, f"Processed {len(self.groups_data)} groups")
                        
                        # Create output directory
                        output_dir = "output"
                        if not os.path.exists(output_dir):
                            os.makedirs(output_dir)
                        
                        self.progress_updated.emit(15, "Created output directory")
                        
                        # Import video processing libraries
                        try:
                            import cv2
                            import numpy as np
                            from PIL import Image, ImageDraw, ImageFont
                        except ImportError as e:
                            self.finished.emit(False, f"Missing required libraries: {str(e)}\nPlease install: pip install opencv-python pillow")
                            return
                        
                        self.progress_updated.emit(20, "Loading images...")
                        
                        # Video settings - use format selection
                        format_name = self.settings.get('format', 'TikTok Portrait (9:16)')
                        print(f"DEBUG: Selected format: {format_name}")
                        
                        # Get format from VideoFormatManager
                        from video_formats import VideoFormatManager
                        format_manager = VideoFormatManager()
                        video_format = format_manager.get_format(format_name)
                        print(f"DEBUG: Using video format: {video_format.name} ({video_format.width}x{video_format.height})")
                        
                        width = video_format.width
                        height = video_format.height
                        fps = self.settings.get('fps', 30)
                        duration_per_image = self.settings.get('duration', 3.0)
                        transition_type = self.settings.get('transition', 'None')
                        print(f"DEBUG: MainWindow video generation settings - transition_type: '{transition_type}'")
                        
                        # Store format for use in text positioning
                        self.current_video_format = video_format
                        
                        # Create video writer
                        try:
                            fourcc = cv2.VideoWriter_fourcc(*'mp4v')
                            print(f"DEBUG: Creating video writer with dimensions: {width}x{height}")
                            out = cv2.VideoWriter(video_path, fourcc, fps, (width, height))
                            
                            if not out.isOpened():
                                self.finished.emit(False, "Failed to create video writer. Please ensure the output directory is writable.")
                                return
                        except Exception as e:
                            self.finished.emit(False, f"Failed to create video writer: {str(e)}")
                            return
                        
                        # STEP 1: Generate all TTS audio files first (before any video processing)
                        self.progress_updated.emit(25, "Generating voice-over audio...")
                        print("DEBUG: STEP 1 - Generating all TTS audio files first")
                        
                        # Initialize text-to-speech engine using the new TTS system
                        print("DEBUG: Initializing TTS engine...")
                        try:
                            from tts_engines import tts_manager
                            
                            # Get voice settings and configuration from passed parameters
                            voice_settings = self.settings
                            voice_config = self.voice_config
                            
                            voice_name = voice_settings.get('voice', 'David (English Male)')
                            user_speed = voice_settings.get('speed', 1.0)
                            user_pitch = voice_settings.get('pitch', 0.0)
                            user_volume = voice_settings.get('volume', 1.0)
                            
                            print(f"DEBUG: Video generation - Settings from voice_settings: speed={user_speed}, pitch={user_pitch}, volume={user_volume}")
                            print(f"DEBUG: Video generation - All voice_settings keys: {list(voice_settings.keys())}")
                            
                            # Get voice configuration
                            base_rate = voice_config.get('base_rate', 150)
                            pitch_offset = voice_config.get('pitch_offset', 0)
                            voice_volume = voice_config.get('volume', 1.0)
                            voice_id = voice_config.get('voice_id', None)
                            
                            # Calculate final settings
                            final_rate = user_speed
                            final_pitch = user_pitch + pitch_offset
                            final_volume = user_volume * voice_volume
                                    
                            print(f"DEBUG: TTS settings - Voice: {voice_name}")
                            print(f"DEBUG: Voice config - Base rate: {base_rate}, Pitch offset: {pitch_offset}, Voice volume: {voice_volume}")
                            print(f"DEBUG: Final settings - Rate: {final_rate}, Pitch: {final_pitch}, Volume: {final_volume}")
                            
                            # Use the voice configuration that was passed to the worker
                            engine_name = voice_config.get('engine_name', 'Microsoft Edge (Free)')
                            voice_id = voice_config.get('voice_id', 'en-GB-SoniaNeural')
                            
                            print(f"DEBUG: Using voice configuration: {voice_config}")
                            print(f"DEBUG: Engine: {engine_name}, Voice ID: {voice_id}")
                            
                            # Verify the engine is available
                            engines = tts_manager.get_available_engines()
                            if not engines:
                                raise Exception("No TTS engines available")
                            
                            # Check if the selected engine is available
                            selected_engine = None
                            for engine in engines:
                                if engine.name == engine_name:
                                    selected_engine = engine
                                    break
                            
                            if not selected_engine:
                                raise Exception(f"TTS engine '{engine_name}' not available")
                                
                        except Exception as e:
                            print(f"DEBUG: ERROR initializing TTS engine: {str(e)}")
                            self.progress_updated.emit(30, f"TTS engine initialization failed: {str(e)}")
                            raise e
                        
                        # Generate TTS audio files for each group
                        audio_files = []
                        total_audio_duration = 0
                        print("DEBUG: Generating TTS audio files")
                        
                        if engine:
                            try:
                                import wave
                                import struct
                                import tempfile
                                
                                # Generate TTS audio for each group
                                total_groups = len([g for g in self.groups_data if g.get('text', '').strip()])
                                current_group = 0
                                
                                for group_idx, group_data in enumerate(self.groups_data):
                                    text = group_data.get('text', '')
                                    if text and text.strip():
                                        current_group += 1
                                        print(f"DEBUG: Generating TTS for group {group_idx + 1}: '{text[:50]}...'")
                                        
                                        # Update progress with animated spinner
                                        progress = 10 + int((current_group / total_groups) * 10)  # 10% to 20%
                                        spinner_chars = ['⠋', '⠙', '⠹', '⠸', '⠼', '⠴', '⠦', '⠧', '⠇', '⠏']
                                        # Use time-based animation for smoother spinner
                                        import time
                                        spinner_index = int(time.time() * 10) % len(spinner_chars)
                                        spinner = spinner_chars[spinner_index]
                                        self.progress_updated.emit(progress, f"{spinner} Generating voice for group {group_idx + 1}/{len(self.groups_data)}...")
                                        
                                        # Create temporary file for TTS output
                                        wav_folder = self.get_wav_files_folder()
                                        audio_path = os.path.join(wav_folder, f"audio_group_{group_idx}.wav")
                                        
                                        print(f"DEBUG: Starting TTS generation for group {group_idx + 1}")
                                        # Use the new TTS system
                                        try:
                                            from tts_engines import tts_manager
                                            
                                            # Use the voice configuration that was already determined above
                                            # engine_name and voice_id are already set from voice_config
                                            print(f"DEBUG: Using configured TTS engine: {engine_name} with voice: {voice_id}")
                                        except Exception as e:
                                            print(f"DEBUG: Failed to initialize TTS engine for group {group_idx + 1}: {e}")
                                            raise Exception(f"TTS engine initialization failed: {e}")
                                        
                                        # Calculate target duration for this group
                                        # Use a reasonable duration based on text length, but not too long
                                        words_count = len(text.split())
                                        target_audio_duration = max(3.0, (words_count / 150) * 60)  # Minimum 3 seconds, or based on word count
                                        
                                        print(f"DEBUG: Group {group_idx + 1} - Target audio duration: {target_audio_duration:.2f}s")
                                        
                                        # Generate TTS audio using Azure TTS
                                        try:
                                            print(f"DEBUG: TTS generation call - rate={user_speed}, volume={user_volume}, target_duration={target_audio_duration}")
                                            success = tts_manager.generate_speech(
                                                text=text,
                                                engine_name=engine_name,
                                                voice_id=voice_id,
                                                output_path=audio_path,
                                                rate=user_speed,
                                                volume=user_volume,
                                                pitch=user_pitch,
                                                target_duration=target_audio_duration
                                            )
                                            
                                            if success:
                                                print(f"DEBUG: TTS generation successful for group {group_idx + 1}")
                                            else:
                                                print(f"DEBUG: TTS generation failed for group {group_idx + 1}")
                                                raise Exception(f"TTS audio generation failed for group {group_idx + 1}")
                                            
                                        except Exception as tts_e:
                                            print(f"DEBUG: TTS generation failed for group {group_idx + 1}: {tts_e}")
                                            raise tts_e
                                            

                                        
                                        # Check if file was created and has content
                                        if os.path.exists(audio_path) and os.path.getsize(audio_path) > 0:
                                            audio_files.append(audio_path)
                                            print(f"DEBUG: Generated TTS audio for group {group_idx + 1}: {audio_path}")
                                        else:
                                            print(f"DEBUG: TTS failed for group {group_idx + 1}, stopping video generation")
                                            raise Exception(f"TTS audio generation failed for group {group_idx + 1}")
                                    
                            except Exception as e:
                                print(f"DEBUG: ERROR generating TTS audio: {str(e)}")
                                self.progress_updated.emit(60, f"TTS audio generation failed: {str(e)}")
                                raise e
                        

                        

                        
                        print(f"DEBUG: Successfully generated {len(audio_files)} TTS audio files")
                        
                        # STEP 2: Start video processing only after all TTS is complete
                        self.progress_updated.emit(20, f"Generated {len(audio_files)} audio files - starting video processing")
                        
                        print("DEBUG: STEP 2 - All TTS audio generated successfully, starting video processing...")
                        self.progress_updated.emit(25, "Processing groups with text animation...")
                        print("DEBUG: Starting video processing for groups...")
                        
                        # Process each group with synchronized timing
                        total_video_duration = 0
                        group_durations = []
                        
                        # First pass: get durations from actual WAV files - no estimation
                        for group_idx, group_data in enumerate(self.groups_data):
                            text = group_data.get('text', '')
                            if text:
                                # Get actual audio duration using moviepy for accurate timing
                                wav_folder = self.get_wav_files_folder()
                                audio_path = os.path.join(wav_folder, f"audio_group_{group_idx}.wav")
                                
                                if not os.path.exists(audio_path):
                                    error_msg = f"ERROR: Audio file not found for group {group_idx + 1}: {audio_path}"
                                    print(f"DEBUG: {error_msg}")
                                    raise Exception(error_msg)
                                
                                audio_clip = None
                                try:
                                    from moviepy import AudioFileClip
                                    audio_clip = AudioFileClip(audio_path)
                                    group_duration = audio_clip.duration
                                    print(f"DEBUG: Group {group_idx + 1} - Actual WAV duration: {group_duration:.2f}s")
                                except Exception as e:
                                    error_msg = f"ERROR: Could not read audio duration for group {group_idx + 1}: {e}"
                                    print(f"DEBUG: {error_msg}")
                                    raise Exception(error_msg)
                                finally:
                                    # Ensure audio_clip is properly closed
                                    if audio_clip:
                                        try:
                                            audio_clip.close()
                                        except:
                                            pass
                                
                                group_durations.append(group_duration)
                                total_video_duration += group_duration
                            else:
                                group_durations.append(0)
                        
                        print(f"DEBUG: Total video duration: {total_video_duration:.2f}s")
                        
                        # Second pass: generate video frames with proper timing
                        current_time = 0
                        for group_idx, group_data in enumerate(self.groups_data):
                            print(f"DEBUG: Processing group {group_idx + 1}/{len(self.groups_data)}")
                            if self.is_cancelled:
                                out.release()
                                return
                            
                            images = group_data.get('images', [])
                            text = group_data.get('text', '')
                            font_name = group_data.get('font', 'Arial')
                            font_size = group_data.get('font_size', 80)
                            line_spacing = group_data.get('line_spacing', 1.2)
                            
                            print(f"DEBUG: Group {group_idx + 1} - Font: {font_name}, Size: {font_size}, Spacing: {line_spacing}")
                            print(f"DEBUG: Group {group_idx + 1} - Text: '{text[:50]}{'...' if len(text) > 50 else ''}'")
                            
                            if not images or not text:
                                continue
                            
                            # Group processing progress is now handled by video processors
                            # No duplicate progress messages here
                            
                            # Get the duration for this group
                            group_duration = group_durations[group_idx]
                            if group_duration <= 0:
                                continue
                            
                            # Calculate frames needed for this group
                            frames_needed = int(fps * group_duration)
                            print(f"DEBUG: Group {group_idx + 1} - Generating {frames_needed} frames over {group_duration:.2f}s")
                            
                            # Update progress for frame calculation
                            frame_msg = f"Group {group_idx + 1} - Generating {frames_needed} frames over {group_duration:.2f}s"
                            print(f"DEBUG: Emitting frame progress: {frame_msg}")
                            self.progress_updated.emit(55 + (group_idx * 8) + 2, frame_msg)
                            time.sleep(0.3)
                            
                            # Analyze text timing for progressive display
                            self.word_timing = []
                            if text:
                                # Use the actual audio duration for video duration - no multiplier
                                # This ensures audio and video are synchronized
                                target_video_duration = group_duration
                                
                                print(f"DEBUG: Group {group_idx + 1} - Audio duration: {group_duration:.2f}s, Video duration: {target_video_duration:.2f}s (synchronized)")
                                self.word_timing = self.analyze_text_timing(text, target_video_duration, fps)
                                print(f"DEBUG: Group {group_idx + 1} - Analyzed {len(self.word_timing)} words for progressive display")
                                
                                # Update progress for text analysis
                                analysis_msg = f"Group {group_idx + 1} - Analyzed {len(self.word_timing)} words for progressive display"
                                print(f"DEBUG: Emitting analysis progress: {analysis_msg}")
                                self.progress_updated.emit(55 + (group_idx * 8) + 1, analysis_msg)
                                time.sleep(0.3)
                                
                                print(f"DEBUG: Group {group_idx + 1} - First word timing: {self.word_timing[0] if self.word_timing else 'None'}")
                                
                                # Keep the original group duration (no change needed)
                                frames_needed = int(fps * group_duration)
                                print(f"DEBUG: Group {group_idx + 1} - Generating {frames_needed} frames over {group_duration:.2f}s")
                            
                            # Track the current frame number within the group
                            group_frame_offset = 0
                            
                            # Calculate how long each image should be shown
                            if len(images) > 1:
                                image_duration = group_duration / len(images)
                                frames_per_image = int(fps * image_duration)
                            else:
                                frames_per_image = frames_needed
                            
                            # Process each image in the group with synchronized timing
                            previous_image = None
                            for img_idx, img_path in enumerate(images):
                                print(f"DEBUG: Processing image {img_idx + 1}/{len(images)} in group {group_idx + 1}: {os.path.basename(img_path)}")
                                
                                # Image processing progress is now handled by video processors
                                # No duplicate progress messages here
                                
                                if self.is_cancelled:
                                    out.release()
                                    return
                                
                                try:
                                    print(f"DEBUG: Loading image: {img_path}")
                                    # Load and resize image to square format for top section
                                    img = cv2.imread(img_path)
                                    if img is None:
                                        print(f"DEBUG: ERROR - Could not load image: {img_path}")
                                        self.progress_updated.emit(65, f"Could not load image: {img_path}")
                                        continue
                                    print(f"DEBUG: Successfully loaded image: {img.shape}")
                                    
                                    # Create a black background for the full video frame
                                    frame = np.zeros((height, width, 3), dtype=np.uint8)
                                    print(f"DEBUG: Created frame with dimensions: {frame.shape} (height={height}, width={width})")
                                    
                                    # Calculate image dimensions (format-specific)
                                    if hasattr(self, 'current_video_format') and self.current_video_format:
                                        if self.current_video_format.name == "TikTok Portrait (9:16)":
                                            # TikTok: image takes top half
                                            top_half_height = height // 2
                                            image_y = 0
                                            image_height = top_half_height
                                            image_width = width
                                        elif self.current_video_format.name == "Instagram Square (1:1)":
                                            # Instagram: image fills entire frame
                                            image_y = 0
                                            image_height = height
                                            image_width = width
                                        elif self.current_video_format.name == "YouTube Landscape (16:9)":
                                            # YouTube: image takes left 60%
                                            image_y = 0
                                            image_height = height
                                            image_width = int(width * 0.6)  # 60% of width
                                            print(f"DEBUG: YouTube Landscape - Image dimensions: y={image_y}, height={image_height}, width={image_width}")
                                        else:
                                            # Default: TikTok style
                                            top_half_height = height // 2
                                            image_y = 0
                                            image_height = top_half_height
                                            image_width = width
                                    else:
                                        # Fallback to TikTok style
                                        top_half_height = height // 2
                                        image_y = 0
                                        image_height = top_half_height
                                        image_width = width
                                    
                                    # Resize image to fill the specified area
                                    img_resized = cv2.resize(img, (image_width, image_height))
                                    print(f"DEBUG: Resized image to: {img_resized.shape}")
                                    
                                    # Apply transition effect if there are multiple images and transition is enabled
                                    print(f"DEBUG: Transition check - images: {len(images)}, transition_type: '{transition_type}', previous_image: {previous_image is not None}")
                                    if len(images) > 1 and transition_type != 'None' and previous_image is not None:
                                        # Calculate transition progress (0.0 to 1.0)
                                        transition_duration = settings.get('transition_duration', 15)  # Default 15 frames
                                        transition_frames = min(transition_duration, frames_per_image // 4)  # Transition over 1/4 of image duration or custom duration
                                        if frame_num < transition_frames:
                                            # Apply transition effect
                                            progress = frame_num / transition_frames
                                            frame = self.apply_transition_effect(
                                                frame, previous_image, img_resized, transition_type, progress, 
                                                image_y, image_height, image_width
                                            )
                                        else:
                                            # No transition, place image directly
                                            frame[image_y:image_y+image_height, 0:image_width] = img_resized
                                            print(f"DEBUG: Placed image at frame[{image_y}:{image_y+image_height}, 0:{image_width}]")
                                    else:
                                        # Place image in the specified section
                                        frame[image_y:image_y+image_height, 0:image_width] = img_resized
                                        print(f"DEBUG: Placed image at frame[{image_y}:{image_y+image_height}, 0:{image_width}]")
                                    
                                    # Store current image for next transition
                                    previous_image = img_resized.copy()
                                    
                                    # Convert to PIL for text overlay
                                    frame_pil = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
                                    draw = ImageDraw.Draw(frame_pil)
                                    
                                    # Scale font size proportionally from preview (400px) to video output (800px)
                                    # Preview is 400px wide, video is 800px wide, so scale by 800/400 = 2
                                    # Add some extra scaling for better visibility in video output
                                    preview_width = 400
                                    video_width = width  # This is 800px
                                    font_scale_factor = (video_width / preview_width) * 1.25  # 2.5x scaling for better visibility
                                    scaled_font_size = int(font_size * font_scale_factor)
                                    
                                    print(f"DEBUG: Scaling font from preview size {font_size} to video size {scaled_font_size} (scale factor: {font_scale_factor})")
                                    
                                    # Try to load font with multiple fallback options
                                    font = None
                                    font_paths = [
                                        f"C:/Windows/Fonts/{font_name}.ttf",
                                        f"C:/Windows/Fonts/{font_name}.TTF",
                                        f"C:/Windows/Fonts/{font_name.lower()}.ttf",
                                        f"C:/Windows/Fonts/{font_name.lower()}.TTF",
                                        f"C:/Windows/Fonts/arial.ttf",
                                        f"C:/Windows/Fonts/ARIAL.TTF",
                                        f"C:/Windows/Fonts/arial.ttc",
                                        f"C:/Windows/Fonts/ARIAL.TTC"
                                    ]
                                    
                                    for font_path in font_paths:
                                        try:
                                            if os.path.exists(font_path):
                                                font = ImageFont.truetype(font_path, scaled_font_size)
                                                print(f"DEBUG: Successfully loaded font from {font_path}")
                                                break
                                        except Exception as e:
                                            continue
                                    
                                    if font is None:
                                        print(f"DEBUG: Failed to load font {font_name}, using default font")
                                        # Use default font without additional scaling to maintain consistency
                                        font = ImageFont.load_default()
                                    
                                    # Calculate text area (format-specific)
                                    if hasattr(self, 'current_video_format') and self.current_video_format:
                                        if self.current_video_format.name == "TikTok Portrait (9:16)":
                                            # TikTok: text area is bottom half
                                            text_area_y = image_height  # Start right below the image
                                            text_area_height = height - text_area_y
                                        elif self.current_video_format.name == "Instagram Square (1:1)":
                                            # Instagram: text area is bottom 200px of image
                                            text_area_y = height - 200
                                            text_area_height = 200
                                        elif self.current_video_format.name == "YouTube Landscape (16:9)":
                                            # YouTube: text area is bottom 150px of image
                                            text_area_y = height - 150
                                            text_area_height = 150
                                        else:
                                            # Default: TikTok style
                                            text_area_y = image_height
                                            text_area_height = height - text_area_y
                                    else:
                                        # Fallback to TikTok style
                                        text_area_y = image_height
                                        text_area_height = height - text_area_y
                                    
                                    # Split text into lines for better display
                                    lines = text.split('\n')
                                    if not lines:
                                        lines = [text]
                                    
                                    # Calculate line height using the scaled font size
                                    line_height = int(scaled_font_size * line_spacing)
                                    total_text_height = len(lines) * line_height
                                    
                                    # Start text position (format-specific)
                                    if hasattr(self, 'current_video_format') and self.current_video_format:
                                        # Use format-specific text positioning
                                        if self.current_video_format.name == "TikTok Portrait (9:16)":
                                            # TikTok: text below image
                                            text_start_y = text_area_y + 20  # Start 20px below the image area
                                        elif self.current_video_format.name == "Instagram Square (1:1)":
                                            # Instagram: text overlay on bottom of image
                                            text_start_y = height - 200 + 50  # 200px from bottom, centered
                                        elif self.current_video_format.name == "YouTube Landscape (16:9)":
                                            # YouTube: text overlay on bottom of image
                                            text_start_y = height - 150 + 30  # 150px from bottom, centered
                                        else:
                                            # Default: text below image
                                            text_start_y = text_area_y + 20
                                    else:
                                        # Fallback to original TikTok logic
                                        text_start_y = text_area_y + 20
                                    
                                    # Check if text fits and adjust font size/line spacing if needed
                                    max_text_height = height - text_start_y - 10  # Leave 10px margin from bottom (use more space)
                                    
                                    if total_text_height > max_text_height:
                                        print(f"DEBUG: Text too tall ({total_text_height}px) for available space ({max_text_height}px), adjusting...")
                                        
                                        # Try reducing line spacing first
                                        adjusted_line_spacing = line_spacing
                                        adjusted_font_size = scaled_font_size
                                        
                                        # Reduce line spacing until text fits or we reach minimum
                                        while total_text_height > max_text_height and adjusted_line_spacing > 1.0:
                                            adjusted_line_spacing -= 0.1
                                            line_height = int(adjusted_font_size * adjusted_line_spacing)
                                            total_text_height = len(lines) * line_height
                                            print(f"DEBUG: Trying line spacing {adjusted_line_spacing:.2f}, height: {total_text_height}px")
                                        
                                        # If still too tall, reduce font size
                                        if total_text_height > max_text_height:
                                            print(f"DEBUG: Still too tall, reducing font size...")
                                            reduction_factor = max_text_height / total_text_height * 0.9  # 10% safety margin
                                            adjusted_font_size = int(adjusted_font_size * reduction_factor)
                                            line_height = int(adjusted_font_size * adjusted_line_spacing)
                                            total_text_height = len(lines) * line_height
                                            print(f"DEBUG: Reduced font size to {adjusted_font_size}, height: {total_text_height}px")
                                            
                                            # Reload font with adjusted size
                                            for font_path in font_paths:
                                                try:
                                                    if os.path.exists(font_path):
                                                        font = ImageFont.truetype(font_path, adjusted_font_size)
                                                        print(f"DEBUG: Reloaded font with adjusted size {adjusted_font_size}")
                                                        break
                                                except Exception as e:
                                                    continue
                                        
                                        # Update the values for use in text drawing
                                        scaled_font_size = adjusted_font_size
                                        line_spacing = adjusted_line_spacing
                                        line_height = int(scaled_font_size * line_spacing)
                                        print(f"DEBUG: Final text fitting - Font size: {scaled_font_size}, Line spacing: {line_spacing:.2f}, Height: {total_text_height}px")
                                    
                                    print(f"DEBUG: Generating {frames_per_image} frames for image {img_idx + 1} (font: {font_name}, size: {font_size}, spacing: {line_spacing})")
                                    
                                    # Initialize last frame storage for this group
                                    group_last_frame_pil = None
                                    
                                    for frame_num in range(frames_per_image):
                                        # Calculate the absolute frame number within the group
                                        absolute_frame_num = group_frame_offset + frame_num
                                        
                                        # Update progress every 30 frames to avoid spam
                                        if frame_num % 30 == 0:
                                            print(f"DEBUG: Generating frame {frame_num + 1}/{frames_per_image}")
                                            # Calculate progress percentage for this frame within the group
                                            frame_progress = (frame_num / frames_per_image) * 100
                                            total_progress = 55 + (group_idx * 8) + 2 + int(frame_progress * 0.05)  # Spread over 5% of total progress
                                            self.progress_updated.emit(total_progress, f"Group {group_idx + 1} - Frame {frame_num + 1}/{frames_per_image}")
                                        
                                        if self.is_cancelled:
                                            out.release()
                                            return
                                        
                                        # Create a copy of the base frame
                                        current_frame = frame_pil.copy()
                                        current_draw = ImageDraw.Draw(current_frame)
                                        
                                        # Use progressive text display (word-by-word animation)
                                        display_text = text
                                        if text and hasattr(self, 'word_timing') and self.word_timing:
                                            # Find the current progressive text for this absolute frame
                                            current_progressive_text = ""
                                            for timing in self.word_timing:
                                                if absolute_frame_num >= timing['start_frame']:
                                                    current_progressive_text = timing['progressive_text']
                                                else:
                                                    break
                                            
                                            if current_progressive_text:
                                                display_text = current_progressive_text
                                                # Debug: Print progressive text every 30 frames
                                                if absolute_frame_num % 30 == 0:
                                                    print(f"DEBUG: Group {group_idx + 1} - Frame {absolute_frame_num} - Progressive text: '{display_text[:50]}{'...' if len(display_text) > 50 else ''}'")
                                        
                                        # Debug: Show timing mismatch for first few frames
                                        if absolute_frame_num < 10:
                                            audio_time = absolute_frame_num / fps
                                            print(f"DEBUG: Frame {absolute_frame_num} - Video time: {audio_time:.2f}s - Audio should be at: {audio_time:.2f}s")
                                        
                                        # Split display text into lines and apply word wrapping like preview pane
                                        display_lines = []
                                        for line in display_text.split('\n'):
                                            if line.strip():
                                                words = line.split()
                                                if not words:
                                                    continue
                                                    
                                                current_line = words[0]
                                                for i in range(1, len(words)):
                                                    word = words[i]
                                                    test_line = current_line + " " + word
                                                    
                                                    # Check if line fits in text area width using actual font metrics
                                                    bbox = current_draw.textbbox((0, 0), test_line, font=font)
                                                    text_width = bbox[2] - bbox[0]
                                                    
                                                    # Use proper margins like the preview (40px on each side = 80px total)
                                                    if text_width <= width - 80:
                                                        current_line = test_line
                                                    else:
                                                        if current_line:
                                                            display_lines.append(current_line)
                                                        current_line = word
                                                
                                                if current_line:
                                                    display_lines.append(current_line)
                                        
                                        if not display_lines:
                                            display_lines = [display_text]
                                        
                                        # Text wrapping completed for this frame
                                        
                                        # Calculate total height of all lines to check if they fit
                                        lines_to_draw = []
                                        cumulative_height = 0
                                        
                                        for line_idx, line in enumerate(display_lines):
                                            if line.strip():  # Only process non-empty lines
                                                bbox = current_draw.textbbox((0, 0), line, font=font)
                                                text_height = bbox[3] - bbox[1]
                                                line_y = text_start_y + cumulative_height
                                                
                                                # Check if adding this line would go beyond the bottom of the video
                                                if line_y + text_height > height - 10:  # Leave 10px margin from bottom (use more space)
                                                    print(f"DEBUG: Stopping text at line {line_idx + 1} - would exceed bottom margin (line_y: {line_y}, text_height: {text_height}, height: {height})")
                                                    break  # Stop processing more lines
                                                
                                                lines_to_draw.append((line, line_y, bbox))
                                                cumulative_height += line_height  # Use line_height for consistent spacing
                                        
                                        # Debug output for text positioning (only once per frame)
                                        if frame_num == 0:  # Only print on first frame
                                            print(f"DEBUG: Text positioning - Total lines to draw: {len(lines_to_draw)}, Video height: {height}, Text start Y: {text_start_y}, Cumulative height: {cumulative_height}")
                                        
                                        # Draw each line that fits
                                        for line, line_y, bbox in lines_to_draw:
                                                # Calculate text width for centering using actual font metrics
                                                text_width = bbox[2] - bbox[0]
                                                text_x = (width - text_width) // 2
                                                
                                                # Draw text with outline for better visibility
                                                outline_color = (0, 0, 0)  # Black outline
                                                text_color = (255, 255, 255)  # White text
                                                
                                                # Draw outline (thicker for better visibility)
                                                for dx in [-3, -2, -1, 0, 1, 2, 3]:
                                                    for dy in [-3, -2, -1, 0, 1, 2, 3]:
                                                        if dx != 0 or dy != 0:
                                                            current_draw.text((text_x + dx, line_y + dy), line, font=font, fill=outline_color)
                                                
                                                # Draw main text
                                                current_draw.text((text_x, line_y), line, font=font, fill=text_color)
                                        
                                        # Convert back to OpenCV format and write frame
                                        frame_cv = cv2.cvtColor(np.array(current_frame), cv2.COLOR_RGB2BGR)
                                        out.write(frame_cv)
                                        
                                        # Store the last frame for pause (keep as PIL format for reuse)
                                        group_last_frame_pil = current_frame.copy()
                                    
                                    print(f"DEBUG: Completed generating frames for image {img_idx + 1}")
                                    
                                    # Update the group frame offset for the next image
                                    group_frame_offset += frames_per_image
                                    
                                except Exception as e:
                                    print(f"DEBUG: ERROR processing image {img_path}: {str(e)}")
                                    self.progress_updated.emit(65, f"Error processing image {img_path}: {str(e)}")
                                    continue
                        
                        print(f"DEBUG: Completed processing group {group_idx + 1}")
                        self.progress_updated.emit(55 + ((group_idx + 1) * 8) + 7, f"Completed Group {group_idx + 1}/{len(self.groups_data)}")
                        
                        # Add pause between groups (except after the last group)
                        if group_idx < len(self.groups_data) - 1:  # Not the last group
                            pause_duration = self.settings.get('pause', 1.0)  # Get pause setting from settings
                            pause_frames = int(fps * pause_duration)
                            print(f"DEBUG: Adding {pause_frames} pause frames ({pause_duration:.2f}s) after group {group_idx + 1}")
                            
                            # Use the last frame from this group for the pause (keep image and text visible)
                            if group_last_frame_pil is not None:
                                pause_frame_cv = cv2.cvtColor(np.array(group_last_frame_pil), cv2.COLOR_RGB2BGR)
                                print(f"DEBUG: Using last frame from group {group_idx + 1} for pause")
                            else:
                                # Fallback to black frame if no last frame available
                                pause_frame_cv = np.zeros((height, width, 3), dtype=np.uint8)
                                print(f"DEBUG: No last frame available for group {group_idx + 1}, using black frame")
                            
                            # Write pause frames (reuse the last frame)
                            for _ in range(pause_frames):
                                if self.is_cancelled:
                                    out.release()
                                    return None
                                out.write(pause_frame_cv)
                                                
                        self.progress_updated.emit(95, "Finalizing video...")
                        print("DEBUG: Starting video finalization...")
                        
                        # Release video writer
                        try:
                            print("DEBUG: Releasing video writer...")
                            out.release()
                            print("DEBUG: Video writer released successfully")
                        except Exception as e:
                            print(f"DEBUG: ERROR releasing video writer: {str(e)}")
                            self.progress_updated.emit(95, f"Warning: Error releasing video writer: {str(e)}")
                        
                        # Add synchronized audio to the video
                        if audio_files and os.path.exists(video_path) and os.path.getsize(video_path) > 0:
                            print("DEBUG: Adding synchronized audio to video...")
                            self.progress_updated.emit(98, "Adding synchronized audio to video...")
                            try:
                                from moviepy import VideoFileClip, AudioFileClip, CompositeAudioClip
                                print("DEBUG: moviepy imported successfully")
                                
                                # Load the video
                                video_clip = VideoFileClip(video_path)
                                
                                # Create a synchronized audio track by concatenating audio files
                                # First, let's create a list of audio files in order
                                audio_files_ordered = []
                                for group_idx, group_data in enumerate(self.groups_data):
                                    text = group_data.get('text', '')
                                    if not text:
                                        continue
                                    
                                    # Get the duration for this group
                                    group_duration = group_durations[group_idx]
                                    if group_duration <= 0:
                                        continue
                                    
                                    # Find corresponding audio file
                                    audio_file = os.path.join(output_dir, f"audio_group_{group_idx}.wav")
                                    if os.path.exists(audio_file):
                                        audio_files_ordered.append(audio_file)
                                        print(f"DEBUG: Added audio file for group {group_idx + 1}: {audio_file}")
                                
                                if audio_files_ordered:
                                    # Load all audio clips and add pause audio between groups
                                    audio_clips_with_pauses = []
                                    pause_duration = self.settings.get('pause', 1.0)
                                    
                                    for i, audio_file in enumerate(audio_files_ordered):
                                        # Add the group audio
                                        audio_clip = AudioFileClip(audio_file)
                                        audio_clips_with_pauses.append(audio_clip)
                                        print(f"DEBUG: Added audio clip {i+1} duration: {audio_clip.duration:.2f}s")
                                        
                                        # Add pause audio after each group (except the last one)
                                        if i < len(audio_files_ordered) - 1:  # Not the last group
                                                                                     # Create silence clip for pause duration using MoviePy's built-in method
                                         from moviepy.audio.AudioClip import AudioClip
                                         import numpy as np
                                         
                                         # Use MoviePy's built-in silence generation
                                         sample_rate = 22050  # Standard sample rate
                                         silence_samples = int(pause_duration * sample_rate)
                                         
                                         # Create silence using a simple lambda that returns 0
                                         silence_clip = AudioClip(lambda t: 0.0, duration=pause_duration)
                                         silence_clip.fps = sample_rate
                                         
                                         audio_clips_with_pauses.append(silence_clip)
                                         print(f"DEBUG: Added pause audio duration: {pause_duration:.2f}s after group {i+1}")
                                    
                                    # Concatenate all audio clips with pauses for sequential playback
                                    print("DEBUG: Concatenating all audio clips with pauses for full audio")
                                    from moviepy.audio.AudioClip import concatenate_audioclips
                                    combined_audio = concatenate_audioclips(audio_clips_with_pauses)
                                    print(f"DEBUG: Combined audio duration: {combined_audio.duration:.2f}s")
                                    
                                    # Store the clips for cleanup
                                    audio_clips = audio_clips_with_pauses
                                    
                                if audio_clips:
                                    # Add audio to video using the older method
                                    print(f"DEBUG: Video clip duration: {video_clip.duration:.2f}s")
                                    print(f"DEBUG: Combined audio duration: {combined_audio.duration:.2f}s")
                                    
                                    # Use the actual audio duration without extending with silence
                                    final_audio = combined_audio
                                    print(f"DEBUG: Using actual audio duration: {final_audio.duration:.2f}s")
                                    print(f"DEBUG: Video duration: {video_clip.duration:.2f}s")
                                    
                                    # Ensure audio duration matches video duration exactly
                                    if video_clip.duration > combined_audio.duration:
                                        print(f"DEBUG: Video is longer than audio by {video_clip.duration - combined_audio.duration:.2f}s")
                                        print("DEBUG: Extending audio with silence to match video duration")
                                        
                                        # Calculate how much silence to add
                                        silence_needed = video_clip.duration - combined_audio.duration
                                        
                                                                                # Create silence clip for the remaining duration using MoviePy's built-in method
                                        from moviepy.audio.AudioClip import AudioClip
                                        import numpy as np
                                        
                                        # Use MoviePy's built-in silence generation
                                        sample_rate = 22050  # Standard sample rate
                                        
                                        # Create silence using a simple lambda that returns 0
                                        silence_clip = AudioClip(lambda t: 0.0, duration=silence_needed)
                                        silence_clip.fps = sample_rate
                                        
                                        # Concatenate the combined audio with the silence
                                        final_audio = concatenate_audioclips([combined_audio, silence_clip])
                                        print(f"DEBUG: Extended audio duration: {final_audio.duration:.2f}s")
                                        
                                        # Add silence clip to cleanup list
                                        audio_clips.append(silence_clip)
                                    else:
                                        final_audio = combined_audio
                                    
                                    # Use the compatible method for this MoviePy version
                                    print("DEBUG: Using video_clip.audio assignment method...")
                                    final_video = video_clip
                                    final_video.audio = final_audio
                                    print("DEBUG: Successfully used video_clip.audio assignment")
                                    
                                    # Save the synchronized video
                                    final_video_path = video_path.replace('.mp4', '_synchronized.mp4')
                                    final_video.write_videofile(final_video_path, codec='libx264', audio_codec='aac')
                                    
                                    # Clean up
                                    try:
                                        video_clip.close()
                                        final_video.close()
                                        for clip in audio_clips:
                                            try:
                                                clip.close()
                                            except:
                                                pass
                                    except Exception as cleanup_error:
                                        print(f"DEBUG: Error during cleanup: {cleanup_error}")
                                    
                                    # Delete the original video file (without audio) and rename synchronized file
                                    if os.path.exists(video_path):
                                        os.remove(video_path)
                                        print(f"DEBUG: Deleted original video file: {video_path}")
                                    
                                    # Rename synchronized file to original name
                                    os.rename(final_video_path, video_path)
                                    print(f"DEBUG: Renamed synchronized video to: {video_path}")
                                    self.progress_updated.emit(99, "Synchronized audio-video created successfully!")
                                else:
                                    print("DEBUG: No valid audio clips found")
                                    
                            except ImportError as e:
                                print(f"DEBUG: moviepy import error: {e}")
                                self.progress_updated.emit(99, "moviepy not available for synchronization")
                            except Exception as e:
                                print(f"DEBUG: ERROR creating synchronized video: {str(e)}")
                                self.progress_updated.emit(99, f"Warning: Could not create synchronized video: {str(e)}")
                        else:
                            if not os.path.exists(video_path) or os.path.getsize(video_path) == 0:
                                print("DEBUG: Video file was not created or is empty - video generation failed")
                                raise Exception("Video generation failed - no video file was created")
                            else:
                                print("DEBUG: No audio files to process")
                        
                        # Calculate generation time
                        generation_time = time.time() - generation_start_time
                        minutes = int(generation_time // 60)
                        seconds = int(generation_time % 60)
                        if minutes > 0:
                            generation_time_str = f"{minutes} minute{'s' if minutes != 1 else ''} {seconds} second{'s' if seconds != 1 else ''}"
                        else:
                            generation_time_str = f"{seconds} second{'s' if seconds != 1 else ''}"
                        
                        self.progress_updated.emit(100, "Video generation completed!")
                        print("DEBUG: Video generation completed successfully!")
                        
                        # Play completion sound
                        import winsound
                        winsound.MessageBeep()
                        
                        self.finished.emit(True, f"Video generated successfully!\nSaved to: {video_path}\nGeneration time: {generation_time_str}")
                        
                    except Exception as e:
                        self.finished.emit(False, f"Error generating video: {str(e)}")
                
                def cancel(self):
                    self.is_cancelled = True
                
                def apply_transition_effect(self, frame, old_image, new_image, transition_type, progress, y, height, width):
                    """Apply transition effect between images"""
                    import cv2
                    import numpy as np
                    
                    # Create a copy of the frame
                    result_frame = frame.copy()
                    
                    if transition_type == 'Crossfade':
                        # Crossfade: blend between old and new image
                        alpha = progress
                        result_frame[y:y+height, 0:width] = cv2.addWeighted(
                            old_image, 1 - alpha, new_image, alpha, 0
                        )
                    
                    elif transition_type == 'Fade In/Out':
                        # Fade in the new image over the old image
                        alpha = progress
                        result_frame[y:y+height, 0:width] = cv2.addWeighted(
                            old_image, 1 - alpha, new_image, alpha, 0
                        )
                    
                    elif transition_type == 'Zoom In':
                        # Zoom in effect
                        scale = 1.0 + (progress * 0.5)  # Scale from 1.0 to 1.5
                        scaled_width = int(width * scale)
                        scaled_height = int(height * scale)
                        scaled_img = cv2.resize(new_image, (scaled_width, scaled_height))
                        
                        # Center the scaled image
                        start_x = max(0, (scaled_width - width) // 2)
                        start_y = max(0, (scaled_height - height) // 2)
                        end_x = min(scaled_width, start_x + width)
                        end_y = min(scaled_height, start_y + height)
                        
                        result_frame[y:y+height, 0:width] = scaled_img[start_y:end_y, start_x:end_x]
                    
                    elif transition_type == 'Zoom Out':
                        # Zoom out effect
                        scale = 1.5 - (progress * 0.5)  # Scale from 1.5 to 1.0
                        scaled_width = int(width * scale)
                        scaled_height = int(height * scale)
                        scaled_img = cv2.resize(new_image, (scaled_width, scaled_height))
                        
                        # Center the scaled image
                        start_x = max(0, (scaled_width - width) // 2)
                        start_y = max(0, (scaled_height - height) // 2)
                        end_x = min(scaled_width, start_x + width)
                        end_y = min(scaled_height, start_y + height)
                        
                        result_frame[y:y+height, 0:width] = scaled_img[start_y:end_y, start_x:end_x]
                    
                    elif transition_type == 'Slide Left':
                        # Slide from right to left
                        offset = int(width * (1 - progress))
                        # Ensure valid indices
                        if offset >= 0 and offset + width <= new_image.shape[1]:
                            result_frame[y:y+height, 0:width] = new_image[:, offset:offset+width]
                        else:
                            # Fallback to crossfade if indices are invalid
                            alpha = progress
                            result_frame[y:y+height, 0:width] = cv2.addWeighted(
                                old_image, 1 - alpha, new_image, alpha, 0
                            )
                    
                    elif transition_type == 'Slide Right':
                        # Slide from left to right
                        offset = int(width * progress)
                        # Ensure valid indices
                        if offset >= 0 and offset + width <= new_image.shape[1]:
                            result_frame[y:y+height, 0:width] = new_image[:, offset:offset+width]
                        else:
                            # Fallback to crossfade if indices are invalid
                            alpha = progress
                            result_frame[y:y+height, 0:width] = cv2.addWeighted(
                                old_image, 1 - alpha, new_image, alpha, 0
                            )
                    
                    elif transition_type == 'Slide Up':
                        # Slide from bottom to top
                        offset = int(height * (1 - progress))
                        # Ensure valid indices
                        if offset >= 0 and offset + height <= new_image.shape[0]:
                            result_frame[y:y+height, 0:width] = new_image[offset:offset+height, :]
                        else:
                            # Fallback to crossfade if indices are invalid
                            alpha = progress
                            result_frame[y:y+height, 0:width] = cv2.addWeighted(
                                old_image, 1 - alpha, new_image, alpha, 0
                            )
                    
                    elif transition_type == 'Slide Down':
                        # Slide from top to bottom
                        offset = int(height * progress)
                        # Ensure valid indices
                        if offset >= 0 and offset + height <= new_image.shape[0]:
                            result_frame[y:y+height, 0:width] = new_image[offset:offset+height, :]
                        else:
                            # Fallback to crossfade if indices are invalid
                            alpha = progress
                            result_frame[y:y+height, 0:width] = cv2.addWeighted(
                                old_image, 1 - alpha, new_image, alpha, 0
                            )
                    
                    elif transition_type == 'Wipe Left':
                        # Wipe from right to left
                        wipe_width = int(width * progress)
                        if wipe_width > 0:
                            result_frame[y:y+height, 0:wipe_width] = new_image[:, width-wipe_width:width]
                    
                    elif transition_type == 'Wipe Right':
                        # Wipe from left to right
                        wipe_width = int(width * progress)
                        if wipe_width > 0:
                            result_frame[y:y+height, width-wipe_width:width] = new_image[:, 0:wipe_width]
                    
                    elif transition_type == 'Dissolve':
                        # Dissolve effect using random noise
                        mask = np.random.random((height, width)) < progress
                        mask = mask.astype(np.uint8) * 255
                        mask = cv2.cvtColor(mask, cv2.COLOR_GRAY2BGR)
                        result_frame[y:y+height, 0:width] = cv2.addWeighted(
                            old_image, 1 - progress, new_image, progress, 0
                        )
                    
                    elif transition_type == 'Blur Transition':
                        # Blur transition
                        blur_amount = int(20 * (1 - progress))  # Blur decreases as transition progresses
                        if blur_amount > 0:
                            blurred_img = cv2.GaussianBlur(new_image, (blur_amount, blur_amount), 0)
                            result_frame[y:y+height, 0:width] = cv2.addWeighted(
                                old_image, 1 - progress, blurred_img, progress, 0
                            )
                        else:
                            result_frame[y:y+height, 0:width] = new_image
                    
                    else:
                        # Default: no transition
                        result_frame[y:y+height, 0:width] = new_image
                    
                    return result_frame
                
                def analyze_text_timing(self, text, audio_duration, fps):
                    """Analyze text and create word-by-word timing for progressive display while preserving line breaks"""
                    if not text:
                        return []
                    
                    # Split text into lines first, then words within each line
                    lines = text.strip().split('\n')
                    all_words = []
                    word_to_line_map = []
                    
                    for line_idx, line in enumerate(lines):
                        if line.strip():
                            # Split by whitespace but preserve punctuation without extra spaces
                            words = line.split()
                            for word in words:
                                # Keep punctuation attached to words, don't add extra spaces
                                all_words.append(word)
                                word_to_line_map.append(line_idx)
                    
                    if not all_words:
                        return []
                    
                    # Calculate timing for each word
                    word_duration = audio_duration / len(all_words)
                    print(f"DEBUG: Word timing calculation - Audio duration: {audio_duration:.2f}s, Words: {len(all_words)}, Word duration: {word_duration:.2f}s")
                    word_timing = []
                    
                    for i, word in enumerate(all_words):
                        start_time = i * word_duration
                        end_time = (i + 1) * word_duration
                        
                        # Convert to frame numbers
                        start_frame = int(start_time * fps)
                        end_frame = int(end_time * fps)
                        
                        # Build progressive text with line breaks preserved
                        progressive_lines = []
                        current_line_words = []
                        current_line_idx = 0
                        
                        for j in range(i + 1):
                            word_line_idx = word_to_line_map[j]
                            
                            if word_line_idx > current_line_idx and current_line_words:
                                progressive_lines.append(' '.join(current_line_words))
                                current_line_words = []
                                current_line_idx = word_line_idx
                            
                            current_line_words.append(all_words[j])
                        
                        if current_line_words:
                            progressive_lines.append(' '.join(current_line_words))
                        
                        progressive_text = '\n'.join(progressive_lines)
                        
                        word_timing.append({
                            'word': word,
                            'start_frame': start_frame,
                            'end_frame': end_frame,
                            'progressive_text': progressive_text,
                            'start_time': start_time,
                            'end_time': end_time
                        })
                    
                    return word_timing
                

            
            # Create and start worker thread
            settings = self.settings_widget.get_settings() if self.settings_widget else {}
            
            # Get voice configuration from settings widget
            if not self.settings_widget:
                error_msg = "ERROR: Settings widget not found. Cannot determine voice configuration."
                print(f"DEBUG: Main window - {error_msg}")
                raise Exception(error_msg)
            
            # Get the current voice selection
            current_voice = self.settings_widget.voice_combo.currentText()
            print(f"DEBUG: Main window - Current voice selection: '{current_voice}'")
            
            # Get voice configuration
            voice_config = self.settings_widget.get_voice_config()
            print(f"DEBUG: Main window - Voice config from get_voice_config: {voice_config}")
            
            # Validate voice configuration
            if not voice_config or not voice_config.get('voice_id'):
                error_msg = "ERROR: Invalid voice configuration. No voice ID found."
                print(f"DEBUG: Main window - {error_msg}")
                print(f"DEBUG: Main window - Voice config received: {voice_config}")
                raise Exception(error_msg)
            
            print(f"DEBUG: Main window - Final voice config: {voice_config}")
            worker = VideoGenerationWorker(self.groups_data.copy(), settings, voice_config)
            
            # Track generation start time
            generation_start_time = datetime.now()
            
            def update_progress(progress, message):
                print(f"DEBUG: Modal progress update - {progress}%: {message}")
                progress_bar.setValue(progress)
                status_label.setText(message)
                
                # Calculate elapsed time
                elapsed = datetime.now() - generation_start_time
                elapsed_seconds = int(elapsed.total_seconds())
                elapsed_minutes = elapsed_seconds // 60
                elapsed_seconds = elapsed_seconds % 60
                
                # Format elapsed time
                if elapsed_minutes > 0:
                    elapsed_str = f"{elapsed_minutes}:{elapsed_seconds:02d}"
                else:
                    elapsed_str = f"{elapsed_seconds}s"
                
                log_text.append(f"[{elapsed_str}] {message}")
                log_text.verticalScrollBar().setValue(log_text.verticalScrollBar().maximum())
                # Force immediate update
                dialog.processEvents()
            
            def request_file_path():
                # Open file dialog to select where to save the video
                from PyQt6.QtWidgets import QFileDialog
                
                # Use the last output folder if available
                default_path = os.path.join(self.get_last_video_output_folder(), 
                                          f"video_{datetime.now().strftime('%Y%m%d_%H%M%S')}.mp4")
                
                file_path, _ = QFileDialog.getSaveFileName(
                    dialog,
                    "Save Video As",
                    default_path,
                    "MP4 Files (*.mp4);;All Files (*)"
                )
                
                if file_path:
                    # Ensure .mp4 extension
                    if not file_path.lower().endswith('.mp4'):
                        file_path += '.mp4'
                    worker.video_path = file_path
                    
                    # Save the folder path for next time
                    folder_path = os.path.dirname(file_path)
                    self.update_last_video_output_folder(folder_path)
                    self.save_settings()
                    
                    # Calculate elapsed time for this message
                    elapsed = datetime.now() - generation_start_time
                    elapsed_seconds = int(elapsed.total_seconds())
                    elapsed_minutes = elapsed_seconds // 60
                    elapsed_seconds = elapsed_seconds % 60
                    
                    if elapsed_minutes > 0:
                        elapsed_str = f"{elapsed_minutes}:{elapsed_seconds:02d}"
                    else:
                        elapsed_str = f"{elapsed_seconds}s"
                    
                    log_text.append(f"[{elapsed_str}] Selected save location: {file_path}")
                else:
                    # User cancelled, stop the worker
                    worker.cancel()
                    dialog.reject()
            
            def on_finished(success, message):
                if success:
                    progress_bar.setValue(100)
                    status_label.setText("Video generation completed!")
                    # Calculate elapsed time for this message
                    elapsed = datetime.now() - generation_start_time
                    elapsed_seconds = int(elapsed.total_seconds())
                    elapsed_minutes = elapsed_seconds // 60
                    elapsed_seconds = elapsed_seconds % 60
                    
                    if elapsed_minutes > 0:
                        elapsed_str = f"{elapsed_minutes}:{elapsed_seconds:02d}"
                    else:
                        elapsed_str = f"{elapsed_seconds}s"
                    
                    log_text.append(f"[{elapsed_str}] {message}")
                    
                    # Extract video path from message
                    video_path = None
                    if "Saved to:" in message:
                        video_path = message.split("Saved to:")[1].strip()
                    
                    # Show success message using QMessageBox
                    from PyQt6.QtWidgets import QMessageBox
                    
                    msg_box = QMessageBox(dialog)
                    msg_box.setWindowTitle("Video Generated Successfully!")
                    msg_box.setText(message)
                    msg_box.setIcon(QMessageBox.Icon.Information)
                    msg_box.setStandardButtons(QMessageBox.StandardButton.Ok)
                    
                    # Add View Video button if video exists
                    if video_path and os.path.exists(video_path):
                        msg_box.addButton("View Video", QMessageBox.ButtonRole.ActionRole)
                    
                    # Apply readable styling with better contrast
                    msg_box.setStyleSheet("""
                        QMessageBox {
                            background-color: #f8f9fa;
                            color: #212529;
                            border: 2px solid #dee2e6;
                            border-radius: 8px;
                            font-size: 12px;
                        }
                        QMessageBox QLabel {
                            color: #212529;
                            font-size: 12px;
                            padding: 10px;
                            font-weight: normal;
                        }
                        QMessageBox QPushButton {
                            background-color: #28a745;
                            color: white;
                            border: 1px solid #1e7e34;
                            padding: 8px 16px;
                            border-radius: 4px;
                            font-size: 12px;
                            font-weight: bold;
                            min-width: 80px;
                        }
                        QMessageBox QPushButton:hover {
                            background-color: #218838;
                            border: 1px solid #1e7e34;
                        }
                        QMessageBox QPushButton:pressed {
                            background-color: #1e7e34;
                            border: 1px solid #155724;
                        }
                    """)
                    
                    result = msg_box.exec()
                    
                    # Handle View Video button click
                    if result == QMessageBox.StandardButton.Ok:
                        dialog.accept()
                    else:
                        # View Video button was clicked
                        self.open_file_with_default_app(video_path)
                    dialog.accept()
                else:
                    progress_bar.setValue(0)
                    status_label.setText("Video generation failed!")
                    log_text.append(f"[{datetime.now().strftime('%H:%M:%S')}] ERROR: {message}")
                    
                    # Show error message
                    self._create_readable_message_box("Error", message, QMessageBox.Icon.Critical)
                    dialog.reject()
            
            def on_cancel():
                worker.cancel()
                status_label.setText("Cancelling...")
                cancel_btn.setEnabled(False)
            
            # Connect signals
            worker.progress_updated.connect(update_progress)
            worker.finished.connect(on_finished)
            worker.request_file_path.connect(request_file_path)
            cancel_btn.clicked.connect(on_cancel)
            
            # Start video generation
            worker.start()
            
            # Show dialog
            dialog.exec()
            
        except Exception as e:
            self._create_readable_message_box("Error", f"Failed to start video generation: {str(e)}", QMessageBox.Icon.Critical)
        




    def open_file_with_default_app(self, file_path):
        """Open a file with the default system application"""
        try:
            if platform.system() == "Windows":
                os.startfile(file_path)
            elif platform.system() == "Darwin":  # macOS
                subprocess.run(["open", file_path])
            else:  # Linux
                subprocess.run(["xdg-open", file_path])
            return True
        except Exception as e:
            print(f"Error opening file: {e}")
            return False
    
    def on_group_data_changed(self):
        """Handle when group data changes"""
        self.update_preview()
        self.validate_buttons()
        
    def on_font_changed(self, new_font):
        """Handle when font is changed in any group - update all groups with the new font"""
        print(f"DEBUG: Font changed to '{new_font}' - updating all groups")
        
        # Update all groups with the new font
        for i, group_data in enumerate(self.groups_data):
            widget = group_data.get('widget')
            if widget and i != self.active_group_index:  # Skip the group that triggered the change
                # Temporarily disconnect the font_changed signal to avoid infinite loops
                try:
                    widget.font_changed.disconnect(self.on_font_changed)
                except:
                    pass  # Signal might not be connected
                
                # Update the font
                widget.font = new_font
                widget.font_combo.setCurrentText(new_font)
                
                # Reconnect the signal
                widget.font_changed.connect(self.on_font_changed)
                
                print(f"DEBUG: Updated group {i + 1} font to '{new_font}'")
        
        # Update preview to reflect changes
        self.update_preview()
        
        # Show status message
        self.status_bar.showMessage(f"All groups updated to use font: {new_font}", 3000)
        
    def on_image_selected(self, image_path):
        """Handle when an image is selected in a group"""
        print(f"DEBUG: Main window received image selection: {image_path}")
        # Update the preview to show the selected image
        if self.preview_widget:
            self.preview_widget.show_image_preview(image_path)
        
    def validate_buttons(self):
        """Validate and enable/disable buttons based on current group content"""
        # Enable Save Draft button if at least one group exists
        has_groups = len(self.groups_data) > 0
        self.save_draft_btn.setEnabled(has_groups)
        
        if has_groups:
            self.save_draft_btn.setToolTip("Save all groups as a draft")
        else:
            self.save_draft_btn.setToolTip("Create at least one group to save draft")
        
        # Load Draft button is always enabled (can load even when no groups exist)
        self.load_draft_btn.setToolTip("Load a previously saved draft")
        
        if self.active_group_index >= 0 and self.active_group_index < len(self.groups_data):
            current_widget = self.groups_data[self.active_group_index]['widget']
            
            # Check if group has at least one image and some text
            has_images = len(current_widget.images) > 0
            has_text = current_widget.text.strip() != ""
            
            # Enable buttons only if both conditions are met
            is_valid = has_images and has_text
            
            self.save_group_btn.setEnabled(is_valid)
            self.new_group_btn.setEnabled(is_valid)
            
            # Update button tooltips
            if is_valid:
                self.save_group_btn.setToolTip("Save the current group")
                self.new_group_btn.setToolTip("Save current group and create a new one")
            else:
                missing_items = []
                if not has_images:
                    missing_items.append("at least one image")
                if not has_text:
                    missing_items.append("some text")
                
                tooltip_text = f"Add {', '.join(missing_items)} to enable this button"
                self.save_group_btn.setToolTip(tooltip_text)
                self.new_group_btn.setToolTip(tooltip_text)
        else:
            # No active group, disable buttons
            self.save_group_btn.setEnabled(False)
            self.new_group_btn.setEnabled(False)
    
    def browse_image_folder(self):
        """Browse for a folder containing numbered images"""
        from PyQt6.QtWidgets import QFileDialog
        
        folder_path = QFileDialog.getExistingDirectory(
            self, 
            "Select Folder with Numbered Images",
            "",
            QFileDialog.Option.ShowDirsOnly
        )
        
        if folder_path:
            self.folder_path_edit.setText(folder_path)
            self.analyze_image_folder(folder_path)
    
    def analyze_image_folder(self, folder_path):
        """Analyze the folder and detect groups from numbered images"""
        import os
        import re
        
        # Get all image files
        image_extensions = ['.png', '.jpg', '.jpeg', '.gif', '.bmp', '.tiff']
        image_files = []
        
        for filename in os.listdir(folder_path):
            if any(filename.lower().endswith(ext) for ext in image_extensions):
                image_files.append(filename)
        
        # Group images by their prefix (a, b, c, etc.)
        groups = {}
        for filename in image_files:
            # Extract prefix and number (e.g., "a1" from "a1.png")
            match = re.match(r'^([a-z])(\d+)', filename.lower())
            if match:
                prefix = match.group(1)
                number = int(match.group(2))
                
                if prefix not in groups:
                    groups[prefix] = []
                
                groups[prefix].append((number, filename))
        
        # Sort groups by prefix and images by number
        sorted_groups = {}
        for prefix in sorted(groups.keys()):
            sorted_groups[prefix] = sorted(groups[prefix], key=lambda x: x[0])
        
        # Update preview
        preview_text = "Detected Groups:\n\n"
        for i, (prefix, images) in enumerate(sorted_groups.items(), 1):
            preview_text += f"Group {i} ({prefix}):\n"
            for number, filename in images:
                preview_text += f"  - {filename}\n"
            preview_text += "\n"
        
        self.preview_text.setText(preview_text)
        
        # Store the groups data for later use
        self.detected_groups = sorted_groups
        
        # Enable create draft button if we have groups and a draft name
        self.update_create_draft_button()
    
    def update_create_draft_button(self):
        """Update the create draft button state"""
        has_groups = hasattr(self, 'detected_groups') and self.detected_groups
        has_name = bool(self.draft_name_edit.text().strip())
        self.create_draft_btn.setEnabled(has_groups and has_name)
    
    def create_draft_from_folder(self):
        """Create a draft from the detected image groups"""
        if not hasattr(self, 'detected_groups') or not self.detected_groups:
            return
        
        draft_name = self.draft_name_edit.text().strip()
        if not draft_name:
            return
        
        folder_path = self.folder_path_edit.text()
        
        # Create groups data structure
        groups_data = []
        
        for i, (prefix, images) in enumerate(self.detected_groups.items(), 1):
            # Get full paths for images
            image_paths = [os.path.join(folder_path, filename) for number, filename in images]
            
            # Create group data
            group_data = {
                'images': image_paths,
                'text': f'Group {i}',
                'font': 'Arial',
                'font_size': 80,
                'line_spacing': 1.2
            }
            
            groups_data.append(group_data)
        
        # Create draft data
        draft_data = {
            'name': draft_name,
            'groups': groups_data,
            'created_date': datetime.now().isoformat()
        }
        
        # Save draft to output folder
        output_dir = "output"
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)
        
        # Create filename from draft name
        safe_name = "".join(c for c in draft_name if c.isalnum() or c in (' ', '-', '_')).rstrip()
        safe_name = safe_name.replace(' ', '_')
        filename = f"{safe_name}.json"
        file_path = os.path.join(output_dir, filename)
        
        # Save the draft
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(draft_data, f, indent=2, ensure_ascii=False)
        
        # Show success message
        from PyQt6.QtWidgets import QMessageBox
        QMessageBox.information(
            self,
            "Draft Created",
            f"Draft '{draft_name}' created successfully!\n\n"
            f"Groups: {len(groups_data)}\n"
            f"Total images: {sum(len(g['images']) for g in groups_data)}\n\n"
            f"You can now load this draft from the 'Load Draft' button."
        )
        
        # Clear the form
        self.folder_path_edit.clear()
        self.draft_name_edit.clear()
        self.preview_text.clear()
        self.create_draft_btn.setEnabled(False)
        if hasattr(self, 'detected_groups'):
            delattr(self, 'detected_groups')
