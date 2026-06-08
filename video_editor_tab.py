from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
                             QLabel, QComboBox, QFileDialog, QMessageBox, QProgressBar,
                             QDialog, QListWidget, QListWidgetItem)
from PyQt6.QtCore import QThread, pyqtSignal, QTimer, Qt
from PyQt6.QtGui import QPixmap, QPainter, QFont, QColor
import os
import re
import json
import time
import cv2
import numpy as np
from datetime import datetime
from image_group_widget import ImageGroupWidget

class VideoEditorTab(QWidget):
    """Tab for video editing functionality"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.parent = parent
        self.groups_data = []
        self.active_group_index = -1
        self.current_group_container = None
        self.current_group_layout = None
        self.group_dropdown = None
        self.prev_group_btn = None
        self.next_group_btn = None
        self.status_bar = None
        self._saved_draft_snapshot = None
        self._last_loaded_draft_path = None
        self.setup_ui()
        self._update_saved_snapshot()
    
    def setup_ui(self):
        """Setup the video editor tab UI"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(10)
        
        # Create horizontal layout for left and right panels (matching original proportions)
        from PyQt6.QtWidgets import QHBoxLayout
        horizontal_layout = QHBoxLayout()
        horizontal_layout.setSpacing(10)
        
        # Create left panel with group controls
        left_panel = self.create_left_panel()
        
        # Create right panel with preview
        right_panel = self.create_right_panel()
        
        # Controls use two columns on the left; preview stays on the right
        horizontal_layout.addWidget(left_panel, 7)
        horizontal_layout.addWidget(right_panel, 5)
        
        left_panel.setMinimumHeight(480)
        right_panel.setMinimumHeight(480)
        
        layout.addLayout(horizontal_layout)
        
        # Create bottom controls
        bottom_controls = self.create_bottom_controls()
        layout.addWidget(bottom_controls)
        
        # Initialize first group
        self.initialize_first_group()
    
    def create_left_panel(self):
        """Create the left panel with group controls"""
        panel = QWidget()
        panel.setStyleSheet("""
            QWidget {
                background-color: #ffffff;  /* White background */
                border: 1px solid #ddd;
                border-radius: 8px;
            }
        """)
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(10, 10, 10, 10)  # Increased margins
        layout.setSpacing(8)  # Increased spacing
        
        # Title
        title = QLabel("Image group items")
        title.setStyleSheet("font-weight: bold; font-size: 14px; margin-bottom: 10px;")
        layout.addWidget(title)
        
        # Group selection dropdown and navigation buttons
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
                padding: 5px;
                background-color: white;
                min-width: 150px;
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
        
        layout.addLayout(group_selection_layout)
        
        # Group container for dynamic widgets
        self.current_group_container = QWidget()
        self.current_group_layout = QVBoxLayout(self.current_group_container)
        layout.addWidget(self.current_group_container)
        
        # Group management buttons
        button_layout = QHBoxLayout()
        
        new_group_btn = QPushButton("New Group")
        new_group_btn.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50;
                color: white;
                border: none;
                padding: 8px 16px;
                border-radius: 4px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #45a049;
            }
        """)
        new_group_btn.clicked.connect(self.create_new_group)
        button_layout.addWidget(new_group_btn)
        
        delete_group_btn = QPushButton("Delete Group")
        delete_group_btn.setStyleSheet("""
            QPushButton {
                background-color: #f44336;
                color: white;
                border: none;
                padding: 8px 16px;
                border-radius: 4px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #da190b;
            }
        """)
        delete_group_btn.clicked.connect(self.delete_current_group)
        button_layout.addWidget(delete_group_btn)
        
        layout.addLayout(button_layout)
        
        # Set size policy to expand vertically
        from PyQt6.QtWidgets import QSizePolicy
        panel.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Expanding)
        
        panel.setMinimumWidth(640)
        
        return panel
    
    def create_right_panel(self):
        """Create the right panel with preview"""
        panel = QWidget()
        panel.setStyleSheet("""
            QWidget {
                background-color: #ffffff;  /* White background */
                border: 1px solid #ddd;
                border-radius: 8px;
            }
        """)
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(10, 10, 10, 10)  # Increased margins
        layout.setSpacing(8)  # Increased spacing
        
        # Preview label
        preview_label = QLabel("Preview:")
        preview_label.setStyleSheet("font-weight: bold; font-size: 14px; margin-bottom: 10px;")
        layout.addWidget(preview_label)
        
        from slide_preview_widget import SlidePreviewWidget
        self.slide_preview = SlidePreviewWidget()
        self.slide_preview.layout_changed.connect(self._on_slide_layout_changed)
        self.slide_preview.active_text_index_changed.connect(self._on_preview_text_box_selected)
        layout.addWidget(self.slide_preview, 1)
        
        panel.setMinimumWidth(400)
        
        return panel
    
    def create_bottom_controls(self):
        """Create bottom control buttons"""
        panel = QWidget()
        panel.setStyleSheet("""
            QWidget {
                background-color: #ffffff;  /* White background */
                border: 1px solid #ddd;
                border-radius: 8px;
            }
        """)
        layout = QHBoxLayout(panel)
        layout.setContentsMargins(10, 10, 10, 10)  # Increased margins
        layout.setSpacing(10)
        
        # Draft management
        save_draft_btn = QPushButton("Save Draft")
        save_draft_btn.setStyleSheet("""
            QPushButton {
                background-color: #2196F3;
                color: white;
                border: none;
                padding: 8px 16px;
                border-radius: 4px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #1976D2;
            }
        """)
        save_draft_btn.clicked.connect(self.save_draft)
        layout.addWidget(save_draft_btn)
        
        load_draft_btn = QPushButton("Load Draft")
        load_draft_btn.setStyleSheet("""
            QPushButton {
                background-color: #9C27B0;
                color: white;
                border: none;
                padding: 8px 16px;
                border-radius: 4px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #7B1FA2;
            }
        """)
        load_draft_btn.clicked.connect(self.load_draft)
        layout.addWidget(load_draft_btn)
        
        layout.addStretch()
        
        # Video generation
        generate_video_btn = QPushButton("Generate Video")
        generate_video_btn.setStyleSheet("""
            QPushButton {
                background-color: #FF9800;
                color: white;
                border: none;
                padding: 8px 16px;
                border-radius: 4px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #F57C00;
            }
        """)
        generate_video_btn.clicked.connect(self.show_video_settings)
        layout.addWidget(generate_video_btn)
        
        return panel
    
    def initialize_first_group(self):
        """Initialize the first group"""
        self.create_new_group(is_first_group=True)
    
    def create_new_group(self, is_first_group=False):
        """Create a new group"""
        if is_first_group:
            # For the first group, just create it normally
            group_number = 1
            insert_index = 0
        else:
            # Insert after current group
            insert_index = self.active_group_index + 1
            group_number = insert_index + 1
        
        # Create new group widget
        group_widget = ImageGroupWidget(group_number, parent=self.current_group_container)
        group_widget.data_changed.connect(self.on_group_data_changed)
        group_widget.image_selected.connect(self.on_image_selected)
        group_widget.font_changed.connect(self.on_font_changed)
        
        # Insert into groups data at the specified position
        self.groups_data.insert(insert_index, {
            'widget': group_widget,
            'images': [],
            'text': '',
            'font': 'Arial',
            'font_size': 80,
            'line_spacing': 1.2
        })
        
        # Add widget to layout
        self.current_group_layout.addWidget(group_widget)
        group_widget.hide()  # Hide until selected
        
        # Update group numbers for all groups after the inserted one
        self.update_group_numbers()
        
        # Update dropdown
        self.update_group_dropdown()
        
        # Set as active group if it's the first one, otherwise set the new group as active
        if is_first_group:
            self.set_active_group(0)
        else:
            self.set_active_group(insert_index)
    
    def delete_current_group(self):
        """Delete the current group"""
        if self.active_group_index >= 0 and self.active_group_index < len(self.groups_data):
            # Remove widget
            group_data = self.groups_data[self.active_group_index]
            widget = group_data.get('widget')
            if widget:
                widget.setParent(None)
                widget.deleteLater()
            
            # Remove from data
            self.groups_data.pop(self.active_group_index)
            
            # Update active group
            if self.groups_data:
                new_index = min(self.active_group_index, len(self.groups_data) - 1)
                self.set_active_group(new_index)
            else:
                self.active_group_index = -1
                self.update_group_dropdown()
    
    def save_current_group_data(self):
        """Save current group data from widget"""
        if self.active_group_index >= 0 and self.active_group_index < len(self.groups_data):
            group_data = self.groups_data[self.active_group_index]
            widget = group_data.get('widget')
            if widget:
                widget_data = widget.get_group_data()
                group_data.update(widget_data)

    def _collect_draft_payload(self) -> list:
        """Collect serializable draft data for all groups."""
        if self.active_group_index >= 0 and self.active_group_index < len(self.groups_data):
            self.save_current_group_data()
        draft_data = []
        for i, group_data in enumerate(self.groups_data):
            widget = group_data.get('widget')
            if widget:
                widget_data = widget.get_group_data()
                draft_data.append({
                    'group_number': i + 1,
                    'images': widget_data.get('images', []),
                    'text': widget_data.get('text', ''),
                    'font': widget_data.get('font', 'Arial'),
                    'font_size': widget_data.get('font_size', 80),
                    'line_spacing': widget_data.get('line_spacing', 1.2),
                    'font_bold': widget_data.get('font_bold', True),
                    'image_crop': widget_data.get('image_crop', {"left": 0.0, "top": 0.0, "right": 1.0, "bottom": 1.0}),
                    'image_crops': widget_data.get('image_crops', {}),
                    'image_overlays': widget_data.get('image_overlays', {}),
                    'text_box': widget_data.get('text_box', {"x": 0.05, "y": 0.68, "w": 0.9, "h": 0.28}),
                })
        return draft_data

    def _draft_snapshot_str(self) -> str:
        return json.dumps(self._collect_draft_payload(), sort_keys=True, ensure_ascii=False)

    def _update_saved_snapshot(self) -> None:
        self._saved_draft_snapshot = self._draft_snapshot_str()

    def _drafts_dir(self) -> str:
        drafts_dir = self.parent.get_drafts_folder() if hasattr(self.parent, 'get_drafts_folder') else "drafts"
        drafts_dir = os.path.abspath(drafts_dir)
        os.makedirs(drafts_dir, exist_ok=True)
        return drafts_dir

    def _next_draft_filename(self, directory: str | None = None) -> str:
        """Return the next auto-increment draft name in a folder: draft-1.json, draft-2.json, ..."""
        directory = directory or self._drafts_dir()
        pattern = re.compile(r"^draft-(\d+)\.json$", re.IGNORECASE)
        max_n = 0
        if os.path.isdir(directory):
            for name in os.listdir(directory):
                match = pattern.match(name)
                if match:
                    max_n = max(max_n, int(match.group(1)))
        return f"draft-{max_n + 1}.json"

    def _suggested_save_draft_path(self) -> str:
        """Suggest save path from the last loaded draft (e.g. Draft-1.json -> Draft-2.json)."""
        if self._last_loaded_draft_path:
            directory = os.path.dirname(self._last_loaded_draft_path)
            basename = os.path.basename(self._last_loaded_draft_path)
            stem, ext = os.path.splitext(basename)
            if ext.lower() != ".json":
                ext = ".json"
            match = re.match(r"^(.+?)-(\d+)$", stem, re.IGNORECASE)
            if match:
                prefix, num = match.group(1), int(match.group(2))
                return os.path.join(directory, f"{prefix}-{num + 1}{ext}")
            return os.path.join(directory, f"{stem}-2{ext}")

        drafts_dir = self._drafts_dir()
        return os.path.join(drafts_dir, self._next_draft_filename(drafts_dir))

    def has_unsaved_changes(self) -> bool:
        if self._saved_draft_snapshot is None:
            return False
        return self._draft_snapshot_str() != self._saved_draft_snapshot

    def confirm_close(self) -> bool:
        """Return True if the application may close."""
        if not self.has_unsaved_changes():
            return True
        msg = self._create_readable_message_box(
            "Unsaved Changes",
            "You have unsaved changes. Save your draft before closing?",
            QMessageBox.Icon.Warning,
            QMessageBox.StandardButton.Save
            | QMessageBox.StandardButton.Discard
            | QMessageBox.StandardButton.Cancel,
        )
        msg.setDefaultButton(QMessageBox.StandardButton.Save)
        reply = msg.exec()
        if reply == QMessageBox.StandardButton.Cancel:
            return False
        if reply == QMessageBox.StandardButton.Save:
            return self.save_draft()
        return True
    
    def save_current_group(self):
        """Save the current group"""
        self.save_current_group_data()
        self.show_save_alert()
    
    def show_save_alert(self):
        """Show a flash alert when group is saved"""
        msg_box = QMessageBox(self)
        msg_box.setWindowTitle("Desktop Video App - Group Saved!")
        msg_box.setText("Group saved successfully!")
        msg_box.setIcon(QMessageBox.Icon.Information)
        msg_box.setStandardButtons(QMessageBox.StandardButton.Ok)
        
        # Style the message box
        msg_box.setStyleSheet("""
            QMessageBox {
                background-color: #4CAF50;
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
                color: #4CAF50;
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
    
    def save_draft(self) -> bool:
        """Save all groups via file dialog. Returns True if saved."""
        try:
            draft_data = self._collect_draft_payload()
            suggested_path = self._suggested_save_draft_path()
            draft_file, _ = QFileDialog.getSaveFileName(
                self,
                "Save Draft",
                suggested_path,
                "Draft Files (*.json);;All Files (*)",
            )
            if not draft_file:
                return False

            if not draft_file.lower().endswith(".json"):
                draft_file += ".json"

            draft_file = os.path.abspath(draft_file)
            print(f"DEBUG: VideoEditorTab save draft -> {draft_file}")

            with open(draft_file, "w", encoding="utf-8") as f:
                json.dump(draft_data, f, indent=2, ensure_ascii=False)

            self._last_loaded_draft_path = draft_file
            self.show_draft_saved_alert()
            self._update_saved_snapshot()
            if self.status_bar:
                self.status_bar.showMessage(
                    f"Draft saved successfully! {len(draft_data)} groups saved to {draft_file}"
                )
            return True
        except Exception as e:
            # Show error message
            error_msg = QMessageBox(self)
            error_msg.setWindowTitle("Error")
            error_msg.setText(f"Failed to save draft: {str(e)}")
            error_msg.setIcon(QMessageBox.Icon.Critical)
            error_msg.exec()
            if self.status_bar:
                self.status_bar.showMessage(f"Error saving draft: {str(e)}")
            return False
    
    def show_draft_saved_alert(self):
        """Show a flash alert when draft is saved"""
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
    
    def _create_readable_message_box(self, title, text, icon=None, buttons=None):
        """Create a QMessageBox with readable styling"""
        # Set default values if not provided
        if icon is None:
            icon = QMessageBox.Icon.Information
        if buttons is None:
            buttons = QMessageBox.StandardButton.Ok
            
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
        print("DEBUG: VideoEditorTab load_draft() method called")
        try:
            from PyQt6.QtWidgets import QFileDialog
            print("DEBUG: VideoEditorTab - QFileDialog imported successfully")
            
            # Set directory to drafts folder
            drafts_dir = os.path.abspath(self.parent.get_drafts_folder() if hasattr(self.parent, 'get_drafts_folder') else "drafts")
            print(f"DEBUG: VideoEditorTab load draft - Drafts directory path: {drafts_dir}")
            print(f"DEBUG: VideoEditorTab - Current working directory: {os.getcwd()}")
            print(f"DEBUG: VideoEditorTab - os.path.exists(drafts_dir): {os.path.exists(drafts_dir)}")
            
            if not os.path.exists(drafts_dir):
                os.makedirs(drafts_dir)
                print(f"DEBUG: VideoEditorTab load draft - Created drafts directory: {drafts_dir}")
            else:
                print("DEBUG: VideoEditorTab - Drafts directory already exists")
            
            # List contents of drafts directory
            try:
                draft_files = os.listdir(drafts_dir)
                print(f"DEBUG: VideoEditorTab - Draft files in directory: {draft_files}")
            except Exception as e:
                print(f"DEBUG: VideoEditorTab - Error listing drafts directory: {e}")
            
            # Use getOpenFileName which is more reliable
            print("DEBUG: VideoEditorTab - Calling QFileDialog.getOpenFileName")
            print(f"DEBUG: VideoEditorTab - Parent widget: {self}")
            print(f"DEBUG: VideoEditorTab - Title: Select Draft to Load")
            print(f"DEBUG: VideoEditorTab - Directory: {drafts_dir}")
            print(f"DEBUG: VideoEditorTab - Filter: All Files (*);;Draft Files (*.json)")
            
            file_path, _ = QFileDialog.getOpenFileName(
                self,
                "Select Draft to Load",
                drafts_dir,
                "All Files (*);;Draft Files (*.json)"
            )
            
            print(f"DEBUG: VideoEditorTab - getOpenFileName returned: file_path='{file_path}'")
            if file_path:
                print(f"DEBUG: VideoEditorTab - Selected file path: {file_path}")
                print(f"DEBUG: VideoEditorTab - File exists: {os.path.exists(file_path)}")
                print(f"DEBUG: VideoEditorTab - File is file: {os.path.isfile(file_path)}")
                print(f"DEBUG: VideoEditorTab - File size: {os.path.getsize(file_path) if os.path.exists(file_path) else 'N/A'}")
                print("DEBUG: VideoEditorTab - Calling load_draft_file")
                self.load_draft_file(file_path)
            else:
                print("DEBUG: VideoEditorTab - No file selected (file_path is empty or None)")
                
        except Exception as e:
            print(f"DEBUG: VideoEditorTab - Exception in load_draft: {e}")
            print(f"DEBUG: VideoEditorTab - Exception type: {type(e)}")
            import traceback
            print(f"DEBUG: VideoEditorTab - Traceback: {traceback.format_exc()}")
            QMessageBox.critical(self, "Error", f"Failed to load draft: {str(e)}")
    
    def load_draft_file(self, file_path):
        """Load a specific draft file"""
        try:
            print(f"DEBUG: Loading draft file: {file_path}")
            
            # Load and parse the draft file
            with open(file_path, 'r', encoding='utf-8') as f:
                draft_data = json.load(f)
            
            print(f"DEBUG: Draft data keys: {list(draft_data.keys()) if isinstance(draft_data, dict) else 'Not a dict'}")
            
            if not draft_data:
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
            
            # Show success message in status bar only
            if self.status_bar:
                self.status_bar.showMessage(f"Draft loaded successfully! {len(draft_data)} groups restored from {os.path.basename(file_path)}")
            self._last_loaded_draft_path = os.path.abspath(file_path)
            self._update_saved_snapshot()
            
        except FileNotFoundError:
            QMessageBox.critical(self, "Error", "Draft file not found.")
        except json.JSONDecodeError:
            QMessageBox.critical(self, "Error", "Invalid draft file format.")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to load draft: {str(e)}")
    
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
    

    
    def update_group_dropdown(self):
        """Update the group dropdown with current groups"""
        self.group_dropdown.clear()
        for i, group_data in enumerate(self.groups_data):
            group_number = i + 1
            self.group_dropdown.addItem(f"Image Group #{group_number}")
            
    def update_group_numbers(self):
        """Update group numbers for all groups after a new group is inserted"""
        for i, group_data in enumerate(self.groups_data):
            widget = group_data.get('widget')
            if widget:
                new_group_number = i + 1
                widget.group_number = new_group_number
                # Update the group header text
                widget.update_group_header()
    
    def on_group_dropdown_changed(self):
        """Handle when group dropdown selection changes"""
        selected_index = self.group_dropdown.currentIndex()
        if selected_index >= 0 and selected_index < len(self.groups_data):
            self.set_active_group(selected_index)
    
    def previous_group(self):
        """Navigate to previous group"""
        if self.groups_data and self.active_group_index > 0:
            self.set_active_group(self.active_group_index - 1)
    
    def next_group(self):
        """Navigate to next group"""
        if self.groups_data and self.active_group_index < len(self.groups_data) - 1:
            self.set_active_group(self.active_group_index + 1)
    
    def set_active_group(self, group_index):
        """Set the active group"""
        if group_index < 0 or group_index >= len(self.groups_data):
            return
        
        # Hide current active group
        if self.active_group_index >= 0 and self.active_group_index < len(self.groups_data):
            current_group_data = self.groups_data[self.active_group_index]
            current_widget = current_group_data.get('widget')
            if current_widget:
                current_widget.hide()
        
        # Show new active group
        self.active_group_index = group_index
        group_data = self.groups_data[group_index]
        widget = group_data.get('widget')
        if widget:
            widget.show()
        
        # Update dropdown selection
        self.group_dropdown.setCurrentIndex(group_index)
        
        # Update preview
        self.update_preview()
    
    def _on_slide_layout_changed(self):
        if self.active_group_index < 0 or self.active_group_index >= len(self.groups_data):
            return
        widget = self.groups_data[self.active_group_index].get('widget')
        if not widget:
            return
        crop, boxes = self.slide_preview.get_layout()
        widget.update_slide_layout(crop, boxes)

    def _on_preview_text_box_selected(self, index: int):
        if self.active_group_index < 0 or self.active_group_index >= len(self.groups_data):
            return
        widget = self.groups_data[self.active_group_index].get('widget')
        if widget:
            widget.set_active_text_box(index)

    def update_preview(self):
        """Update the interactive slide preview"""
        if self.active_group_index >= 0 and self.active_group_index < len(self.groups_data):
            group_data = self.groups_data[self.active_group_index]
            widget = group_data.get('widget')
            if widget:
                img = ""
                idx = -1
                if widget.images:
                    idx = min(widget.selected_image_index, len(widget.images) - 1)
                    img = widget.images[idx]
                overlay = widget.get_image_overlay(img) if img else {}
                from image_group_widget import _normalize_texts_boxes
                texts, boxes = _normalize_texts_boxes(overlay)
                crop = overlay.get("image_crop", widget.image_crop)
                print(
                    f"CROP_DEBUG: update_preview group={self.active_group_index + 1} "
                    f"image_index={idx} path={img!r} crop={crop}"
                )
                self.slide_preview.set_slide(
                    image_path=img,
                    texts=texts,
                    font_name=overlay.get("font", widget.font),
                    font_size=overlay.get("font_size", widget.font_size),
                    font_bold=overlay.get("font_bold", widget.font_bold),
                    line_spacing=overlay.get("line_spacing", widget.line_spacing),
                    text_align=overlay.get("text_align", widget.text_align),
                    text_color=overlay.get("text_color", widget.text_color),
                    image_crop=crop,
                    text_boxes=boxes,
                    active_text_index=widget.active_text_index,
                )
    
    def on_group_data_changed(self):
        """Handle when group data changes"""
        self.update_preview()
        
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
        
    def on_image_selected(self, image_path):
        """Handle when an image is selected in a group"""
        print(f"DEBUG: Video editor tab received image selection: {image_path}")
        # Update the preview to show the selected image
        if hasattr(self, 'slide_preview'):
            self.update_preview()

    def _collect_text_validation_issues(self) -> list[dict]:
        issues = []
        for group_index, group_data in enumerate(self.groups_data):
            widget = group_data.get('widget')
            if not widget or not hasattr(widget, 'collect_validation_issues'):
                continue
            for issue in widget.collect_validation_issues():
                issues.append({
                    "group_index": group_index,
                    "group_number": widget.group_number,
                    **issue,
                })
        return issues

    def _go_to_validation_issue(self, issue: dict) -> None:
        group_index = issue.get("group_index", -1)
        if group_index < 0 or group_index >= len(self.groups_data):
            return
        self.set_active_group(group_index)
        widget = self.groups_data[group_index].get("widget")
        if widget:
            widget.focus_validation_issue(
                issue.get("image_index", 0),
                issue.get("text_index", 0),
            )
        if hasattr(self, "slide_preview"):
            self.slide_preview.set_active_text_index(issue.get("text_index", 0))
        self.update_preview()
        if self.status_bar:
            words = ", ".join(issue.get("words", [])[:5])
            img_name = os.path.basename(issue.get("image_path", ""))
            self.status_bar.showMessage(
                f"Group {issue.get('group_number')}: {img_name} — check: {words}",
                5000,
            )

    def _show_text_validation_dialog(self, issues: list[dict]) -> str:
        """Return 'continue', 'goto', or 'cancel'."""
        dialog = QDialog(self)
        dialog.setWindowTitle("Text Validation Warnings")
        dialog.setMinimumWidth(520)
        layout = QVBoxLayout(dialog)
        layout.setSpacing(10)

        intro = QLabel(
            "Spelling issues were found. Select an item and click Go to selected "
            "to jump to that image, or generate anyway."
        )
        intro.setWordWrap(True)
        layout.addWidget(intro)

        issue_list = QListWidget()
        for issue in issues:
            img_name = os.path.basename(issue.get("image_path", "image"))
            text_label = f"Text {issue.get('text_index', 0) + 1}"
            words = ", ".join(issue.get("words", [])[:6])
            label = f"Group {issue['group_number']} — {img_name} ({text_label}): {words}"
            item = QListWidgetItem(label)
            item.setData(Qt.ItemDataRole.UserRole, issue)
            issue_list.addItem(item)
        if issue_list.count():
            issue_list.setCurrentRow(0)
        layout.addWidget(issue_list)

        result = {"action": "cancel"}

        def go_to_current():
            item = issue_list.currentItem()
            if not item:
                return
            issue = item.data(Qt.ItemDataRole.UserRole)
            self._go_to_validation_issue(issue)
            result["action"] = "goto"
            dialog.accept()

        issue_list.itemDoubleClicked.connect(lambda _item: go_to_current())

        button_row = QHBoxLayout()
        go_btn = QPushButton("Go to selected")
        go_btn.clicked.connect(go_to_current)
        continue_btn = QPushButton("Generate anyway")
        cancel_btn = QPushButton("Cancel")

        def choose_continue():
            result["action"] = "continue"
            dialog.accept()

        continue_btn.clicked.connect(choose_continue)
        cancel_btn.clicked.connect(dialog.reject)
        button_row.addWidget(go_btn)
        button_row.addStretch()
        button_row.addWidget(continue_btn)
        button_row.addWidget(cancel_btn)
        layout.addLayout(button_row)

        dialog.exec()
        return result["action"]

    def show_video_settings(self):
        """Show video generation dialog with progress"""
        try:
            from PyQt6.QtWidgets import QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QProgressBar, QTextEdit, QFrame
            from PyQt6.QtCore import QTimer, QThread, pyqtSignal
            from PyQt6.QtGui import QFont
            import os
            from datetime import datetime
            
            # Check if we have valid groups to generate video
            if not self.groups_data:
                QMessageBox.warning(self, "Warning", "No groups available. Please create at least one group with images and text.")
                return
            
            # Validate that at least one group has images and text
            valid_groups = 0
            for group_data in self.groups_data:
                widget = group_data.get('widget')
                if widget and len(widget.images) > 0 and widget.text.strip():
                    valid_groups += 1
            
            if valid_groups == 0:
                QMessageBox.warning(self, "Warning", "No valid groups found. Please ensure at least one group has images and text.")
                return
            
            validation_issues = self._collect_text_validation_issues()
            if validation_issues:
                action = self._show_text_validation_dialog(validation_issues)
                if action != "continue":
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
                
                def __init__(self, groups_data, settings=None, voice_config=None):
                    super().__init__()
                    self.groups_data = groups_data
                    self.settings = settings or {}
                    self.voice_config = voice_config or {}
                    self.is_cancelled = False
                    self.output_file_path = None
                    print(f"DEBUG: VideoEditorTab VideoGenerationWorker - Received voice_config: {voice_config}")
                
                def get_format_type(self, format_name):
                    """Convert format name to simplified type (Portrait, Landscape, Square)"""
                    if 'Portrait' in format_name:
                        return 'Portrait'
                    elif 'Landscape' in format_name:
                        return 'Landscape'
                    elif 'Square' in format_name:
                        return 'Square'
                    else:
                        return format_name  # Return original if no match

                def _tts_text_from_overlay(self, overlay: dict) -> str:
                    texts = overlay.get('texts')
                    if texts is None:
                        parts = [overlay.get('text', ''), overlay.get('text2', '')]
                    else:
                        parts = list(texts)
                    return ". ".join(t.strip() for t in parts if t and t.strip())

                def _iter_tts_slides(self, group_data):
                    """Yield (img_idx, text) for each slide that needs TTS audio."""
                    overlays = group_data.get('image_overlays', {})
                    images = group_data.get('images', [])
                    if overlays:
                        for img_idx, img_path in enumerate(images):
                            ov = overlays.get(img_path, {})
                            text = self._tts_text_from_overlay(ov)
                            if text:
                                yield img_idx, text
                    else:
                        text = group_data.get('text', '')
                        if text and text.strip():
                            yield None, text

                def _collect_tts_tasks(self, video_groups_data):
                    tasks = []
                    for group_idx, group_data in enumerate(video_groups_data):
                        for img_idx, text in self._iter_tts_slides(group_data):
                            tasks.append((group_idx, group_data, img_idx, text))
                    return tasks

                def _tts_output_path(self, wav_folder, group_idx, img_idx=None):
                    if img_idx is not None:
                        return os.path.join(wav_folder, f"audio_group_{group_idx}_img_{img_idx}.wav")
                    return os.path.join(wav_folder, f"audio_group_{group_idx}.wav")
                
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
                        import time
                        timeout = 30  # 30 seconds timeout
                        start_time = time.time()
                        while self.output_file_path is None and time.time() - start_time < timeout:
                            time.sleep(0.1)
                        
                        if self.output_file_path is None:
                            self.finished.emit(False, "No output file path selected")
                            return
                        
                        # Import video processor
                        from video_processor_main import VideoProcessor
                        
                        # Create video processor
                        processor = VideoProcessor()
                        
                        # Prepare groups data for video generation
                        video_groups_data = []
                        for group_data in self.groups_data:
                            widget = group_data.get('widget')
                            if widget:
                                widget_data = widget.get_group_data()
                                video_groups_data.append(widget_data)
                        
                        # Use passed settings or default settings for video generation
                        if not self.settings:
                            self.settings = {
                            'width': 1080,
                            'height': 1920,
                            'fps': 30,
                            'style': 'standard',
                            'transition': 'crossfade',
                            'output_format': 'mp4'
                        }
                        settings = self.settings
                        print(f"DEBUG: Video generation using settings: {settings}")
                        
                        # Check if "All" format is selected
                        format_name = settings.get('format', 'TikTok Portrait (9:16)')
                        if format_name == 'All':
                            # Generate all three formats sequentially
                            formats_to_generate = [
                                'TikTok Portrait (9:16)',
                                'Instagram Square (1:1)', 
                                'YouTube Landscape (16:9)'
                            ]
                            format_suffixes = ['Portrait', 'Square', 'Landscape']
                            
                            # STEP 1: Generate all TTS audio files once (shared across all formats)
                            self.progress_updated.emit(10, "Generating shared audio files...")
                            print("DEBUG: STEP 1 - Generating shared TTS audio files for all formats")
                            
                            # Initialize text-to-speech engine
                            print("DEBUG: Initializing TTS engine...")
                            try:
                                from tts_engines import tts_manager
                                print("DEBUG: TTS engine initialized successfully")
                            except Exception as e:
                                print(f"DEBUG: ERROR initializing TTS engine: {str(e)}")
                                self.progress_updated.emit(15, f"TTS engine initialization failed: {str(e)}")
                                raise e
                            
                            # Generate TTS audio files once
                            audio_files = []
                            print("DEBUG: Generating shared TTS audio files for all groups")
                            
                            try:
                                import os
                                
                                tts_tasks = self._collect_tts_tasks(video_groups_data)
                                total_tasks = max(len(tts_tasks), 1)
                                for task_num, (group_idx, group_data, img_idx, text) in enumerate(tts_tasks, 1):
                                    slide_label = f"group {group_idx + 1}"
                                    if img_idx is not None:
                                        slide_label += f" image {img_idx + 1}"
                                    print(f"DEBUG: Generating TTS for {slide_label}: '{text[:50]}...'")
                                    progress = 10 + int((task_num / total_tasks) * 15)
                                    self.progress_updated.emit(progress, f"Generating voice for {slide_label} ({task_num}/{len(tts_tasks)})...")
                                    audio_file = self.generate_tts_audio(
                                        group_data, group_idx, self.voice_config, img_idx=img_idx, text=text
                                    )
                                    if audio_file:
                                        audio_files.append(audio_file)
                                        print(f"DEBUG: Generated TTS audio for {slide_label}: {audio_file}")
                                    else:
                                        raise Exception(f"Failed to generate TTS audio for {slide_label}")
                                
                                print(f"DEBUG: Successfully generated {len(audio_files)} TTS audio files")
                                
                                # STEP 2: Generate each format sequentially
                                self.progress_updated.emit(25, "Generated shared audio files - starting format generation...")
                                print("DEBUG: STEP 2 - Generating all formats sequentially")
                                
                                base_output_path = self.output_file_path
                                base_name = os.path.splitext(base_output_path)[0]
                                output_dir = os.path.dirname(base_output_path)
                                
                                successful_formats = []
                                
                                for format_idx, (format_name, suffix) in enumerate(zip(formats_to_generate, format_suffixes)):
                                    if self.is_cancelled:
                                        break
                                    
                                    # Reset progress to 0% for each format and show which format is being generated
                                    format_display_name = format_name.split('(')[0].strip()  # Extract format name without dimensions
                                    
                                    # Convert format name to simplified type (Portrait, Landscape, Square)
                                    format_type = self.get_format_type(format_display_name)
                                    
                                    self.progress_updated.emit(0, f"Generating Video - {format_type}")
                                    print(f"DEBUG: Starting generation of {format_name} ({format_type})")
                                    
                                    # Update progress for format generation (0-100% for each format)
                                    format_progress = int((format_idx / len(formats_to_generate)) * 100)  # 0-100% for each format
                                    self.progress_updated.emit(format_progress, f"Generating {format_type}...")
                                    
                                    # Create format-specific output path
                                    format_output_path = os.path.join(output_dir, f"{base_name}_{suffix}.mp4")
                                    
                                    # Create format-specific settings
                                    format_settings = settings.copy()
                                    format_settings['format'] = format_name
                                    
                                    try:
                                        # Create a custom progress callback that includes the format name
                                        def format_progress_callback(progress, message):
                                            format_type = self.get_format_type(format_name.split('(')[0].strip())
                                            self.progress_updated.emit(progress, f"Generating Video - {format_type}: {message}")
                                        
                                        # Generate video for this format
                                        video_path = self.create_video_with_text_overlay(
                                            video_groups_data, format_settings, format_output_path, 
                                            audio_files, format_progress_callback, self.voice_config
                                        )
                                        
                                        if video_path and os.path.exists(video_path):
                                            successful_formats.append(format_name)
                                            format_type = self.get_format_type(format_name.split('(')[0].strip())
                                            self.progress_updated.emit(100, f"Generating Video - {format_type}: Complete!")
                                            print(f"DEBUG: Successfully generated {format_name} ({format_type}): {video_path}")
                                        else:
                                            format_type = self.get_format_type(format_name.split('(')[0].strip())
                                            self.progress_updated.emit(100, f"Generating Video - {format_type}: Failed!")
                                            print(f"DEBUG: Failed to generate {format_name} ({format_type})")
                                            
                                    except Exception as e:
                                        print(f"DEBUG: ERROR generating {format_name}: {str(e)}")
                                        # Continue with other formats even if one fails
                                
                                # Final progress update
                                if successful_formats:
                                    self.progress_updated.emit(100, f"Generated {len(successful_formats)} formats successfully!")
                                    self.finished.emit(True, f"Generated {len(successful_formats)} formats: {', '.join(successful_formats)}")
                                else:
                                    self.finished.emit(False, "Failed to generate any formats")
                                
                                return
                            
                            except Exception as e:
                                print(f"DEBUG: ERROR in multi-format generation: {str(e)}")
                                self.finished.emit(False, f"Multi-format generation failed: {str(e)}")
                                return
                        
                        # Single format generation (existing logic)
                        self.progress_updated.emit(10, "Starting video generation...")
                        
                        # STEP 1: Generate all TTS audio files first (before any video processing)
                        self.progress_updated.emit(25, "Generating voice-over audio...")
                        print("DEBUG: STEP 1 - Generating all TTS audio files first")
                        
                        # Initialize text-to-speech engine
                        print("DEBUG: Initializing TTS engine...")
                        try:
                            from tts_engines import tts_manager
                            print("DEBUG: TTS engine initialized successfully")
                        except Exception as e:
                            print(f"DEBUG: ERROR initializing TTS engine: {str(e)}")
                            self.progress_updated.emit(30, f"TTS engine initialization failed: {str(e)}")
                            raise e
                        
                        # Generate TTS audio files for each group
                        audio_files = []
                        print("DEBUG: Generating TTS audio files for all groups")
                        
                        try:
                            import os
                            
                            tts_tasks = self._collect_tts_tasks(video_groups_data)
                            total_tasks = max(len(tts_tasks), 1)
                            for task_num, (group_idx, group_data, img_idx, text) in enumerate(tts_tasks, 1):
                                slide_label = f"group {group_idx + 1}"
                                if img_idx is not None:
                                    slide_label += f" image {img_idx + 1}"
                                print(f"DEBUG: Generating TTS for {slide_label}: '{text[:50]}...'")
                                progress = 25 + int((task_num / total_tasks) * 25)
                                self.progress_updated.emit(progress, f"Generating voice for {slide_label} ({task_num}/{len(tts_tasks)})...")
                                audio_path = self.generate_tts_audio(
                                    group_data, group_idx, self.voice_config, img_idx=img_idx, text=text
                                )
                                if audio_path:
                                    audio_files.append(audio_path)
                                    print(f"DEBUG: Generated TTS audio for {slide_label}: {audio_path}")
                                else:
                                    raise Exception(f"TTS audio generation failed for {slide_label} - no audio file created")
                            
                            print(f"DEBUG: Successfully generated {len(audio_files)} TTS audio files")
                            
                        except Exception as e:
                            print(f"DEBUG: ERROR generating TTS audio: {str(e)}")
                            self.progress_updated.emit(50, f"TTS audio generation failed: {str(e)}")
                            raise e
                        
                        # STEP 2: Start video processing only after all TTS is complete
                        self.progress_updated.emit(50, f"Generated {len(audio_files)} audio files - starting video processing")
                        print("DEBUG: STEP 2 - All TTS audio generated successfully, starting video processing...")
                        
                        # Generate video with text overlay and synchronization
                        output_path = self.create_video_with_text_overlay(
                            video_groups_data, 
                            settings, 
                            self.output_file_path,
                            audio_files,
                            lambda progress, message: self.progress_updated.emit(progress + 50, message),  # Offset by 50 since we're past TTS
                            self.voice_config  # Pass voice configuration
                        )
                        
                        # Cleanup
                        processor.cleanup()
                        
                        if self.is_cancelled:
                            self.finished.emit(False, "Video generation cancelled")
                        else:
                            # Calculate generation time
                            generation_time = time.time() - generation_start_time
                            minutes = int(generation_time // 60)
                            seconds = int(generation_time % 60)
                            if minutes > 0:
                                generation_time_str = f"{minutes} minute{'s' if minutes != 1 else ''} {seconds} second{'s' if seconds != 1 else ''}"
                            else:
                                generation_time_str = f"{seconds} second{'s' if seconds != 1 else ''}"
                            
                            self.progress_updated.emit(100, "Video generation completed successfully!")
                            self.finished.emit(True, f"{output_path}\nGeneration time: {generation_time_str}")
                            
                    except Exception as e:
                        print(f"DEBUG: Video generation error: {str(e)}")
                        self.finished.emit(False, f"Error generating video: {str(e)}")
                
                def set_output_file_path(self, file_path):
                    self.output_file_path = file_path
                
                def generate_tts_audio(self, group_data, group_idx, voice_config, img_idx=None, text=None):
                    """Generate TTS audio for one slide (per-image) or legacy group-level audio."""
                    from tts_engines import tts_manager

                    if text is None:
                        if img_idx is not None:
                            images = group_data.get('images', [])
                            overlays = group_data.get('image_overlays', {})
                            if img_idx < len(images):
                                text = overlays.get(images[img_idx], {}).get('text', '')
                        else:
                            text = group_data.get('text', '')
                    if not text or not text.strip():
                        return None

                    engine_name = voice_config.get('engine_name', 'Microsoft Edge (Free)')
                    voice_id = voice_config.get('voice_id', 'en-US-TonyNeural')
                    user_speed = self.settings.get('speed', 1.0)
                    user_pitch = self.settings.get('pitch', 0.0)
                    user_volume = self.settings.get('volume', 1.0)

                    wav_folder = (
                        self.parent.get_wav_files_folder()
                        if hasattr(self.parent, 'get_wav_files_folder')
                        else "output"
                    )
                    if not os.path.exists(wav_folder):
                        os.makedirs(wav_folder)

                    audio_path = self._tts_output_path(wav_folder, group_idx, img_idx)
                    slide_label = f"group {group_idx + 1}"
                    if img_idx is not None:
                        slide_label += f" image {img_idx + 1}"
                    print(f"DEBUG: {slide_label} - generating TTS -> {audio_path}")

                    try:
                        from tts_engines import resolve_tts_audio_path
                        success = tts_manager.generate_speech(
                            text=text,
                            engine_name=engine_name,
                            voice_id=voice_id,
                            output_path=audio_path,
                            rate=user_speed,
                            volume=user_volume,
                            pitch=user_pitch,
                        )
                        resolved = resolve_tts_audio_path(audio_path) if success else None
                        if resolved:
                            return resolved
                        print(f"DEBUG: TTS generation failed for {slide_label}")
                        return None
                    except Exception as e:
                        print(f"DEBUG: TTS generation error for {slide_label}: {e}")
                        return None
                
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
                         # Random dissolve effect
                         mask = np.random.random((height, width)) < progress
                         result_frame[y:y+height, 0:width] = np.where(
                             mask[:, :, np.newaxis], new_image, old_image
                         )
                     
                     elif transition_type == 'Blur Transition':
                         # Blur transition effect
                         if progress < 0.5:
                             # Blur out old image
                             blur_amount = int(progress * 20)
                             blurred_old = cv2.GaussianBlur(old_image, (blur_amount*2+1, blur_amount*2+1), 0)
                             result_frame[y:y+height, 0:width] = blurred_old
                         else:
                             # Blur in new image
                             blur_amount = int((1 - progress) * 20)
                             blurred_new = cv2.GaussianBlur(new_image, (blur_amount*2+1, blur_amount*2+1), 0)
                             result_frame[y:y+height, 0:width] = blurred_new
                     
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
                
                def create_video_with_text_overlay(self, video_groups_data, settings, output_path, audio_files, progress_callback, voice_config=None):
                    """Create video with text overlay and synchronized audio using VideoProcessor"""
                    import os
                    
                    # Create output directory if it doesn't exist
                    output_dir = os.path.dirname(output_path)
                    if not os.path.exists(output_dir):
                        os.makedirs(output_dir)
                    
                    # Use the new VideoProcessor.create_video method which includes opening/closing screens
                    from video_processor_main import VideoProcessor
                    processor = VideoProcessor()
                    
                    # Create a progress wrapper to convert the callback format
                    def progress_wrapper(progress, message):
                        if progress_callback:
                            progress_callback(progress, message)
                    
                    # Call the new create_video method
                    video_path = processor.create_video(video_groups_data, settings, output_path, progress_wrapper)
                    
                    return video_path
                    format_name = settings.get('format', 'TikTok Portrait (9:16)')
                    print(f"DEBUG: Selected format: {format_name}")
                    
                    # Get format from VideoFormatManager
                    from video_formats import VideoFormatManager
                    format_manager = VideoFormatManager()
                    video_format = format_manager.get_format(format_name)
                    print(f"DEBUG: Using video format: {video_format.name} ({video_format.width}x{video_format.height})")
                    
                    width = video_format.width
                    height = video_format.height
                    fps = settings.get('fps', 30)
                    transition_type = settings.get('transition', 'None')
                    
                    # Store format for use in text positioning
                    self.current_video_format = video_format
                    
                    # Convert transition type to proper case for comparison
                    if transition_type == 'none':
                        transition_type = 'None'
                    elif transition_type == 'crossfade':
                        transition_type = 'Crossfade'
                    elif transition_type == 'fade in/out':
                        transition_type = 'Fade In/Out'
                    elif transition_type == 'zoom in':
                        transition_type = 'Zoom In'
                    elif transition_type == 'zoom out':
                        transition_type = 'Zoom Out'
                    elif transition_type == 'slide left':
                        transition_type = 'Slide Left'
                    elif transition_type == 'slide right':
                        transition_type = 'Slide Right'
                    elif transition_type == 'slide up':
                        transition_type = 'Slide Up'
                    elif transition_type == 'slide down':
                        transition_type = 'Slide Down'
                    elif transition_type == 'wipe left':
                        transition_type = 'Wipe Left'
                    elif transition_type == 'wipe right':
                        transition_type = 'Wipe Right'
                    elif transition_type == 'dissolve':
                        transition_type = 'Dissolve'
                    elif transition_type == 'blur transition':
                        transition_type = 'Blur Transition'
                    
                    print(f"DEBUG: Video generation settings - transition_type: '{transition_type}'")
                    
                    # Create output directory if it doesn't exist
                    output_dir = os.path.dirname(output_path)
                    if not os.path.exists(output_dir):
                        os.makedirs(output_dir)
                    
                    # Initialize video writer
                    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
                    video_path = output_path
                    print(f"DEBUG: Creating video writer with dimensions: {width}x{height}")
                    out = cv2.VideoWriter(video_path, fourcc, fps, (width, height))
                    
                    if not out.isOpened():
                        raise Exception("Could not open video writer")
                    
                    # Get group durations from actual WAV files - no estimation
                    group_durations = []
                    for i, group_data in enumerate(video_groups_data):
                        text = group_data.get('text', '')
                        if text and text.strip():
                            wav_folder = self.parent.get_wav_files_folder() if hasattr(self.parent, 'get_wav_files_folder') else "output"
                            audio_file = os.path.join(wav_folder, f"audio_group_{i}.wav")
                            
                            if not os.path.exists(audio_file):
                                error_msg = f"ERROR: Audio file not found for group {i + 1}: {audio_file}"
                                print(f"DEBUG: {error_msg}")
                                raise Exception(error_msg)
                            
                            audio_clip = None
                            try:
                                from moviepy import AudioFileClip
                                audio_clip = AudioFileClip(audio_file)
                                duration = audio_clip.duration
                                group_durations.append(duration)
                                print(f"DEBUG: Group {i + 1} - Actual WAV duration: {duration:.2f}s")
                            except Exception as e:
                                error_msg = f"ERROR: Could not read audio duration for group {i + 1}: {e}"
                                print(f"DEBUG: {error_msg}")
                                raise Exception(error_msg)
                            finally:
                                # Ensure audio_clip is properly closed
                                if audio_clip:
                                    try:
                                        audio_clip.close()
                                    except:
                                        pass
                        else:
                            group_durations.append(0)
                    
                    # Process each group
                    previous_image = None  # Initialize for transitions
                    for group_idx, group_data in enumerate(video_groups_data):
                        if self.is_cancelled:
                            out.release()
                            return None
                        
                        images = group_data.get('images', [])
                        text = group_data.get('text', '')
                        font_name = group_data.get('font', 'Arial')
                        font_size = group_data.get('font_size', 80)
                        line_spacing = group_data.get('line_spacing', 1.2)
                        
                        if not images or not text:
                            continue
                        
                        # Get the duration for this group
                        group_duration = group_durations[group_idx] if group_idx < len(group_durations) else 5.0
                        if group_duration <= 0:
                            group_duration = 5.0  # Default duration
                        
                        # Calculate frames needed for this group
                        frames_needed = int(fps * group_duration)
                        print(f"DEBUG: Group {group_idx + 1} - Generating {frames_needed} frames over {group_duration:.2f}s")
                        
                        # Add animated spinner to group processing
                        spinner_chars = ['⠋', '⠙', '⠹', '⠸', '⠼', '⠴', '⠦', '⠧', '⠇', '⠏']
                        spinner_index = int(time.time() * 8) % len(spinner_chars)
                        spinner = spinner_chars[spinner_index]
                        progress_msg = f"Processing Group {group_idx + 1}"
                        print(f"DEBUG: Emitting progress: {progress_msg}")
                        self.progress_updated.emit(55 + (group_idx * 8), progress_msg)
                        # Longer delay to ensure message is processed and displayed
                        time.sleep(0.5)
                        
                        # Analyze text timing for progressive display
                        word_timing = []
                        if text:
                            # Use the actual audio duration for video duration - no multiplier
                            # This ensures audio and video are synchronized
                            target_video_duration = group_duration
                            
                            print(f"DEBUG: Group {group_idx + 1} - Audio duration: {group_duration:.2f}s, Video duration: {target_video_duration:.2f}s (synchronized)")
                            word_timing = self.analyze_text_timing(text, target_video_duration, fps)
                            print(f"DEBUG: Group {group_idx + 1} - Analyzed {len(word_timing)} words for progressive display")
                            
                            # Update progress for frame calculation
                            frame_msg = f"Group {group_idx + 1} - Generating {frames_needed} frames over {group_duration:.2f}s"
                            print(f"DEBUG: Emitting frame progress: {frame_msg}")
                            self.progress_updated.emit(55 + (group_idx * 8) + 2, frame_msg)
                            time.sleep(0.3)
                            
                            # Update progress for text analysis
                            analysis_msg = f"Group {group_idx + 1} - Analyzed {len(word_timing)} words for progressive display"
                            print(f"DEBUG: Emitting analysis progress: {analysis_msg}")
                            self.progress_updated.emit(55 + (group_idx * 8) + 1, analysis_msg)
                            time.sleep(0.3)
                            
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
                        
                        # Process each image in the group
                        for img_idx, img_path in enumerate(images):
                            # Image processing progress is now handled by video processors
                            # No duplicate progress messages here
                            if self.is_cancelled:
                                out.release()
                                return None
                            
                            try:
                                # Load and resize image
                                img = cv2.imread(img_path)
                                if img is None:
                                    print(f"DEBUG: ERROR - Could not load image: {img_path}")
                                    continue
                                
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
                                 
                                # Place image directly - transitions will be handled in frame generation loop
                                frame[image_y:image_y+image_height, 0:image_width] = img_resized
                                print(f"DEBUG: Placed image at frame[{image_y}:{image_y+image_height}, 0:{image_width}]")
                                
                                # Store current image for next transition
                                previous_image = img_resized.copy()
                                
                                # Convert to PIL for text overlay
                                frame_pil = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
                                draw = ImageDraw.Draw(frame_pil)
                                
                                # Scale font size for video output
                                preview_width = 400
                                video_width = width
                                font_scale_factor = (video_width / preview_width) * 1.25  # 2.5x scaling for better visibility
                                scaled_font_size = int(font_size * font_scale_factor)
                                
                                # Load font
                                font = None
                                font_paths = [
                                    f"C:/Windows/Fonts/{font_name}.ttf",
                                    f"C:/Windows/Fonts/{font_name}.TTF",
                                    f"C:/Windows/Fonts/{font_name.lower()}.ttf",
                                    f"C:/Windows/Fonts/{font_name.lower()}.TTF",
                                    f"C:/Windows/Fonts/arial.ttf",
                                    f"C:/Windows/Fonts/ARIAL.TTF"
                                ]
                                
                                for font_path in font_paths:
                                    try:
                                        if os.path.exists(font_path):
                                            font = ImageFont.truetype(font_path, scaled_font_size)
                                            break
                                    except Exception as e:
                                        continue
                                
                                if font is None:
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
                                        # YouTube: text area is right 40% of frame
                                        text_area_y = 0  # Start from top
                                        text_area_height = height  # Full height
                                    else:
                                        # Default: TikTok style
                                        text_area_y = image_height
                                        text_area_height = height - text_area_y
                                else:
                                    # Fallback to TikTok style
                                    text_area_y = image_height
                                    text_area_height = height - text_area_y
                                
                                # Calculate line height
                                line_height = int(scaled_font_size * line_spacing)
                                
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
                                        # YouTube: text on right side of image
                                        text_start_y = 50  # Start 50px from top
                                    else:
                                        # Default: text below image
                                        text_start_y = text_area_y + 20
                                else:
                                    # Fallback to original TikTok logic
                                    text_start_y = text_area_y + 20
                                
                                # CALCULATE FONT SIZE FOR ENTIRE GROUP TEXT (before frame loop)
                                # First, do word wrapping for the complete text to see how many lines we'll have
                                complete_text_lines = []
                                for line in text.split('\n'):
                                    if line.strip():
                                        words = line.split()
                                        if not words:
                                            continue
                                        
                                        current_line = words[0]
                                        for i in range(1, len(words)):
                                            word = words[i]
                                            test_line = current_line + " " + word
                                            
                                            # Check if line fits in text area width with proper margins
                                            bbox = draw.textbbox((0, 0), test_line, font=font)
                                            text_width = bbox[2] - bbox[0]
                                            
                                            # Use format-specific text width constraints
                                            if hasattr(self, 'current_video_format') and self.current_video_format:
                                                if self.current_video_format.name == "YouTube Landscape (16:9)":
                                                    # YouTube: text constrained to right 40% of frame
                                                    max_line_width = int(width * 0.3)  # 30% of width for text (right side)
                                                else:
                                                    # Other formats: use margins like preview
                                                    max_line_width = width - 80  # 40px on each side
                                            else:
                                                # Default: use margins like preview
                                                max_line_width = width - 80  # 40px on each side
                                            if text_width <= max_line_width:
                                                current_line = test_line
                                            else:
                                                if current_line:
                                                    complete_text_lines.append(current_line)
                                                current_line = word
                                        
                                        if current_line:
                                            complete_text_lines.append(current_line)
                                
                                if not complete_text_lines:
                                    complete_text_lines = [text]
                                
                                # Calculate available height for text (format-specific)
                                if hasattr(self, 'current_video_format') and self.current_video_format:
                                    if self.current_video_format.name == "YouTube Landscape (16:9)":
                                        # YouTube: text can use most of the height since it's on the right side
                                        max_text_height = height - text_start_y - 50  # 50px margin from bottom
                                    else:
                                        # Other formats: use existing logic
                                        max_text_height = height - text_start_y - 10  # Leave 10px margin from bottom
                                else:
                                    # Default: use existing logic
                                    max_text_height = height - text_start_y - 10  # Leave 10px margin from bottom
                                
                                # SEPARATE FONT SIZE CALCULATION FOR EACH FORMAT
                                max_lines = len(complete_text_lines)
                                
                                # TikTok Portrait (9:16) - SEPARATE LOGIC
                                if hasattr(self, 'current_video_format') and self.current_video_format and self.current_video_format.name == "TikTok Portrait (9:16)":
                                    # TikTok: Use original scaling logic (preview pane font size * scale factor)
                                    # Scale font size proportionally from preview (400px) to video output (800px)
                                    # Preview is 400px wide, video is 800px wide, so scale by 800/400 = 2
                                    # Add some extra scaling for better visibility in video output
                                    preview_width = 400
                                    video_width = width  # This is 800px
                                    font_scale_factor = (video_width / preview_width) * 1.25  # 2.5x scaling for better visibility
                                    scaled_font_size = int(font_size * font_scale_factor)
                                    starting_font_size = scaled_font_size  # Define starting_font_size for TikTok
                                    optimal_font_size = scaled_font_size  # Use scaled font size
                                    optimal_line_spacing = line_spacing
                                    print(f"DEBUG: TikTok Portrait - Original font size: {font_size}px, scaled to: {optimal_font_size}px (scale factor: {font_scale_factor})")
                                
                                # Instagram Square (1:1) - SEPARATE LOGIC
                                elif hasattr(self, 'current_video_format') and self.current_video_format and self.current_video_format.name == "Instagram Square (1:1)":
                                    # Instagram Square: Fixed 60px font size for scrolling text
                                    starting_font_size = 60
                                    optimal_font_size = 60  # Force 60px for scrolling
                                    optimal_line_spacing = line_spacing
                                    print(f"DEBUG: Instagram Square - Font size: {optimal_font_size}px (fixed for scrolling)")
                                
                                # YouTube Landscape (16:9) - SEPARATE LOGIC
                                elif hasattr(self, 'current_video_format') and self.current_video_format and self.current_video_format.name == "YouTube Landscape (16:9)":
                                    # YouTube: Use proper scaling like TikTok but for landscape format
                                    # Scale font size proportionally from preview (400px) to video output (1920px)
                                    # Preview is 400px wide, video is 1920px wide, so scale by 1920/400 = 4.8
                                    # Add some extra scaling for better visibility in landscape
                                    preview_width = 400
                                    video_width = width  # This is 1920px for YouTube Landscape
                                    font_scale_factor = (video_width / preview_width) * 0.6  # 2.88x scaling for landscape
                                    scaled_font_size = int(font_size * font_scale_factor)
                                    starting_font_size = scaled_font_size  # Define starting_font_size for YouTube
                                    optimal_font_size = scaled_font_size  # Use scaled font size
                                    optimal_line_spacing = line_spacing
                                    print(f"DEBUG: YouTube Landscape - Original font size: {font_size}px, scaled to: {optimal_font_size}px (scale factor: {font_scale_factor})")
                                
                                # Default fallback
                                else:
                                    # Default: Calculate based on available space
                                    if max_lines > 0:
                                        starting_font_size = max(120, min(300, max_text_height // max_lines))
                                    else:
                                        starting_font_size = 180
                                    optimal_font_size = font_size
                                    optimal_line_spacing = line_spacing
                                    print(f"DEBUG: Default format - Font size: {optimal_font_size}px, max lines: {max_lines}")
                                
                                print(f"DEBUG: Group {group_idx + 1} - Starting font size calculation: {starting_font_size}px, max lines: {max_lines}, max height: {max_text_height}px")
                                optimal_font = None
                                
                                # Create font using the selected font from preview pane
                                for font_path in font_paths:
                                    try:
                                        if os.path.exists(font_path):
                                            optimal_font = ImageFont.truetype(font_path, optimal_font_size)
                                            break
                                    except Exception as e:
                                        continue
                                
                                if optimal_font is None:
                                    optimal_font = ImageFont.load_default()
                                
                                optimal_line_height = int(optimal_font_size * optimal_line_spacing)
                                print(f"DEBUG: Group {group_idx + 1} - Using preview pane font: {font_name}, size: {optimal_font_size}px, spacing: {optimal_line_spacing}")
                                
                                # Update the values for use in text drawing (CONSTANT for entire group)
                                font = optimal_font
                                scaled_font_size = optimal_font_size
                                line_spacing = optimal_line_spacing
                                line_height = optimal_line_height
                                print(f"DEBUG: Group {group_idx + 1} - Final font size: {scaled_font_size}, line spacing: {line_spacing:.2f}, total height: {len(complete_text_lines) * line_height}px")
                                
                                # Initialize last frame storage for this group
                                group_last_frame_pil = None
                                
                                # Generate frames for this image
                                for frame_num in range(frames_per_image):
                                    if self.is_cancelled:
                                        out.release()
                                        return None
                                    
                                    # Calculate the absolute frame number within the group
                                    absolute_frame_num = group_frame_offset + frame_num
                                    
                                    # Create a copy of the base frame
                                    current_frame = frame_pil.copy()
                                    current_draw = ImageDraw.Draw(current_frame)
                                    
                                    # Apply transition effect if this isn't the first image and transition is enabled
                                    if img_idx > 0 and transition_type != 'None' and previous_image is not None:
                                        # Calculate transition progress
                                        transition_frames = settings.get('transition_duration', 15)
                                        if frame_num < transition_frames:
                                            progress = frame_num / transition_frames
                                            print(f"DEBUG: Applying transition - type: {transition_type}, progress: {progress:.2f}, frame: {frame_num}/{transition_frames}")
                                            
                                            # Convert PIL frame to OpenCV for transition
                                            frame_cv = cv2.cvtColor(np.array(current_frame), cv2.COLOR_RGB2BGR)
                                            
                                            # Apply transition effect
                                            frame_cv = self.apply_transition_effect(
                                                frame_cv, previous_image, img_resized, transition_type, progress,
                                                image_y, image_height, image_width
                                            )
                                            
                                            # Convert back to PIL
                                            current_frame = Image.fromarray(cv2.cvtColor(frame_cv, cv2.COLOR_BGR2RGB))
                                            current_draw = ImageDraw.Draw(current_frame)
                                    
                                    # Use progressive text display (word-by-word animation)
                                    display_text = text
                                    if text and word_timing:
                                        # Find the current progressive text for this absolute frame
                                        current_progressive_text = ""
                                        for timing in word_timing:
                                            if absolute_frame_num >= timing['start_frame']:
                                                current_progressive_text = timing['progressive_text']
                                            else:
                                                break
                                        
                                        if current_progressive_text:
                                            display_text = current_progressive_text
                                    
                                    # Format-specific text processing
                                    display_lines = []
                                    if hasattr(self, 'current_video_format') and self.current_video_format:
                                        if self.current_video_format.name == "Instagram Square (1:1)":
                                            # Instagram Square: Single line scrolling text, ignore line breaks
                                            # Join all text into one continuous line
                                            continuous_text = display_text.replace('\n', ' ').replace('  ', ' ').strip()
                                            display_lines = [continuous_text]
                                        else:
                                            # Other formats: Apply word wrapping
                                            for line in display_text.split('\n'):
                                                if line.strip():
                                                    words = line.split()
                                                    if not words:
                                                        continue
                                                    
                                                    current_line = words[0]
                                                    for i in range(1, len(words)):
                                                        word = words[i]
                                                        test_line = current_line + " " + word
                                                        
                                                        # Check if line fits in text area width with proper margins
                                                        bbox = current_draw.textbbox((0, 0), test_line, font=font)
                                                        text_width = bbox[2] - bbox[0]
                                                        
                                                        # Use format-specific text width constraints
                                                        if self.current_video_format.name == "YouTube Landscape (16:9)":
                                                            # YouTube: text constrained to right 40% of frame with proper margins
                                                            text_area_width = int(width * 0.4)  # 40% of width for text (right side)
                                                            max_line_width = text_area_width - 40  # 20px margin on each side of text area
                                                        else:
                                                            # Other formats: use margins like preview
                                                            max_line_width = width - 80  # 40px on each side
                                                        if text_width <= max_line_width:
                                                            current_line = test_line
                                                        else:
                                                            if current_line:
                                                                display_lines.append(current_line)
                                                            current_line = word
                                                    
                                                    if current_line:
                                                        display_lines.append(current_line)
                                    else:
                                        # Default: Apply word wrapping
                                        for line in display_text.split('\n'):
                                            if line.strip():
                                                words = line.split()
                                                if not words:
                                                    continue
                                                
                                                current_line = words[0]
                                                for i in range(1, len(words)):
                                                    word = words[i]
                                                    test_line = current_line + " " + word
                                                    
                                                    # Check if line fits in text area width with proper margins
                                                    bbox = current_draw.textbbox((0, 0), test_line, font=font)
                                                    text_width = bbox[2] - bbox[0]
                                                    
                                                    # Default: use margins like preview
                                                    max_line_width = width - 80  # 40px on each side
                                                    if text_width <= max_line_width:
                                                        current_line = test_line
                                                    else:
                                                        if current_line:
                                                            display_lines.append(current_line)
                                                        current_line = word
                                                
                                                if current_line:
                                                    display_lines.append(current_line)
                                    
                                    if not display_lines:
                                        display_lines = [display_text]
                                    
                                    # Use the font size calculated for the entire group (no adjustment needed per frame)
                                    
                                    # Calculate total height of all lines to check if they fit
                                    lines_to_draw = []
                                    cumulative_height = 0
                                    
                                    for line_idx, line in enumerate(display_lines):
                                        if line.strip():  # Only process non-empty lines
                                            bbox = current_draw.textbbox((0, 0), line, font=font)
                                            text_height = bbox[3] - bbox[1]
                                            line_y = text_start_y + cumulative_height
                                            
                                            # Since we calculated optimal font size for the entire group, all lines should fit
                                            lines_to_draw.append((line, line_y, bbox))
                                            cumulative_height += line_height  # Use line_height for consistent spacing
                                    
                                    # Calculate vertical centering offset for YouTube Landscape format
                                    if hasattr(self, 'current_video_format') and self.current_video_format:
                                        if self.current_video_format.name == "YouTube Landscape (16:9)":
                                            # Calculate total text height and center it vertically in the text area
                                            total_text_height = cumulative_height
                                            text_area_height = height - text_start_y - 50  # Available height for text
                                            vertical_offset = (text_area_height - total_text_height) // 2
                                            
                                            # Adjust all line Y positions for vertical centering
                                            for i in range(len(lines_to_draw)):
                                                line, line_y, bbox = lines_to_draw[i]
                                                lines_to_draw[i] = (line, text_start_y + vertical_offset + (i * line_height), bbox)
                                    
                                    # Debug output for text positioning (only once per frame)
                                    if frame_num == 0:  # Only print on first frame
                                        print(f"DEBUG: Text positioning - Total lines to draw: {len(lines_to_draw)}, Video height: {height}, Text start Y: {text_start_y}, Cumulative height: {cumulative_height}")
                                        print(f"DEBUG: Display text: '{display_text}'")
                                        print(f"DEBUG: Display lines: {display_lines}")
                                    
                                    # Draw each line that fits
                                    for line, line_y, bbox in lines_to_draw:
                                        # Calculate text width and position (format-specific)
                                        text_width = bbox[2] - bbox[0]
                                        if hasattr(self, 'current_video_format') and self.current_video_format:
                                            if self.current_video_format.name == "Instagram Square (1:1)":
                                                # Instagram Square: Scrolling text along the bottom
                                                # Calculate total frames for this group (excluding delay frames)
                                                total_group_frames = frames_per_image * len(images)
                                                
                                                # Calculate scroll speed to end with full text line visible
                                                # Text should start at the very right edge and end with the full text line visible on screen
                                                # End with the text positioned so the full line is visible at the bottom
                                                total_scroll_distance = width + text_width  # From right edge to left edge (full scroll)
                                                
                                                # Ensure we scroll far enough to show the complete text line
                                                # The text should end with the full line visible, not cut off
                                                if total_scroll_distance < width + text_width:
                                                    total_scroll_distance = width + text_width
                                                scroll_speed = total_scroll_distance / total_group_frames
                                                
                                                # Calculate current scroll position
                                                scroll_offset = absolute_frame_num * scroll_speed
                                                
                                                # Start text at the very right edge and scroll left
                                                text_x = width - scroll_offset
                                                
                                                # Ensure text doesn't scroll completely off-screen
                                                # End with the full text line visible at the left edge
                                                # Allow text to scroll until the full line is visible
                                                if text_x < -text_width + width:
                                                    text_x = -text_width + width
                                                
                                                # Ensure text starts at the right edge
                                                if text_x > width:
                                                    text_x = width
                                                
                                                # During delay pauses, keep text at the final position (full line visible)
                                                # The delay frames are handled separately and will reuse the last frame
                                                
                                            elif self.current_video_format.name == "YouTube Landscape (16:9)":
                                                # YouTube: center text within the right 40% of the frame
                                                text_area_left = int(width * 0.6)  # Start of text area (right 40%)
                                                text_area_width = width - text_area_left  # Width of text area
                                                # Center text within the text area
                                                text_x = text_area_left + (text_area_width - text_width) // 2
                                                # Ensure text doesn't go outside the frame
                                                if text_x + text_width > width:
                                                    text_x = width - text_width - 10  # 10px margin from right edge
                                                if text_x < text_area_left:  # Don't go too far left
                                                    text_x = text_area_left + 10  # 10px margin from left edge of text area
                                            else:
                                                # Other formats: center text
                                                text_x = (width - text_width) // 2
                                        else:
                                            # Default: center text
                                            text_x = (width - text_width) // 2
                                        
                                        # Debug output for text drawing
                                        if frame_num == 0:  # Only print on first frame
                                            print(f"DEBUG: Drawing text '{line}' at position ({text_x}, {line_y}) with font size {scaled_font_size}")
                                        
                                        # Draw text with outline for better visibility
                                        outline_color = (0, 0, 0)  # Black outline
                                        text_color = (255, 255, 255)  # White text
                                        
                                        # Draw outline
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
                                
                                # Update the group frame offset for the next image
                                group_frame_offset += frames_per_image
                                
                            except Exception as e:
                                print(f"DEBUG: ERROR processing image {img_path}: {str(e)}")
                                continue
                        
                        # Add pause between groups (except after the last group)
                        if group_idx < len(video_groups_data) - 1:  # Not the last group
                            pause_duration = settings.get('pause', 1.0)  # Get pause setting from settings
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
                    
                    # Release video writer
                    out.release()
                    
                    # Add synchronized audio to the video
                    if audio_files and os.path.exists(video_path) and os.path.getsize(video_path) > 0:
                        print("DEBUG: Adding synchronized audio to video...")
                        try:
                            from moviepy import VideoFileClip, AudioFileClip, concatenate_audioclips
                            
                            # Load the video
                            video_clip = VideoFileClip(video_path)
                            
                            # Create a synchronized audio track by concatenating audio files
                            audio_files_ordered = []
                            for group_idx, group_data in enumerate(video_groups_data):
                                text = group_data.get('text', '')
                                if not text:
                                    continue
                                
                                # Find corresponding audio file
                                wav_folder = self.parent.get_wav_files_folder() if hasattr(self.parent, 'get_wav_files_folder') else "output"
                                audio_file = os.path.join(wav_folder, f"audio_group_{group_idx}.wav")
                                if os.path.exists(audio_file):
                                    audio_files_ordered.append(audio_file)
                            
                            if audio_files_ordered:
                                # Load all audio clips and add pause audio between groups
                                audio_clips_with_pauses = []
                                pause_duration = settings.get('pause', 1.0)
                                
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
                                         
                                         # Create silence using a simple lambda that returns 0
                                         silence_clip = AudioClip(lambda t: 0.0, duration=pause_duration)
                                         silence_clip.fps = sample_rate
                                         
                                         audio_clips_with_pauses.append(silence_clip)
                                         print(f"DEBUG: Added pause audio duration: {pause_duration:.2f}s after group {i+1}")
                                
                                # Concatenate all audio clips with pauses for sequential playback
                                combined_audio = concatenate_audioclips(audio_clips_with_pauses)
                                print(f"DEBUG: Combined audio duration: {combined_audio.duration:.2f}s")
                                
                                # Store the clips for cleanup
                                audio_clips = audio_clips_with_pauses
                                print(f"DEBUG: Video clip duration: {video_clip.duration:.2f}s")
                                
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
                                
                                # Add audio to video (compatible with older MoviePy versions)
                                final_video = video_clip
                                final_video.audio = final_audio
                                
                                # Save the synchronized video with metadata
                                final_video_path = video_path.replace('.mp4', '_synchronized.mp4')
                                
                                # Note: MoviePy version doesn't support metadata parameter
                                # Aspect ratio is handled by video dimensions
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
                                
                                # Delete the original video file and rename synchronized file
                                if os.path.exists(video_path):
                                    os.remove(video_path)
                                
                                os.rename(final_video_path, video_path)
                                print(f"DEBUG: Synchronized video created: {video_path}")
                            
                        except Exception as e:
                            print(f"DEBUG: ERROR creating synchronized video: {str(e)}")
                    
                    # Check if video file was created successfully
                    if not os.path.exists(video_path) or os.path.getsize(video_path) == 0:
                        print("DEBUG: Video file was not created or is empty - video generation failed")
                        raise Exception("Video generation failed - no video file was created")
                    
                    return video_path
            
            # Create and start worker thread
            # Get settings and voice configuration from parent
            settings = self.parent.settings_widget.get_settings() if hasattr(self.parent, 'settings_widget') else {}
            
            # Get voice configuration from parent's settings widget
            if not hasattr(self.parent, 'settings_widget') or not self.parent.settings_widget:
                error_msg = "ERROR: Settings widget not found. Cannot determine voice configuration."
                print(f"DEBUG: VideoEditorTab - {error_msg}")
                raise Exception(error_msg)
            
            voice_config = self.parent.settings_widget.get_voice_config()
            print(f"DEBUG: VideoEditorTab - Got voice config from parent settings widget: {voice_config}")
            
            # Validate voice configuration
            if not voice_config or not voice_config.get('voice_id'):
                error_msg = "ERROR: Invalid voice configuration. No voice ID found."
                print(f"DEBUG: VideoEditorTab - {error_msg}")
                print(f"DEBUG: VideoEditorTab - Voice config received: {voice_config}")
                raise Exception(error_msg)
            
            print(f"DEBUG: VideoEditorTab - Final settings: {settings}")
            print(f"DEBUG: VideoEditorTab - Final voice config: {voice_config}")
            worker = VideoGenerationWorker(self.groups_data.copy(), settings, voice_config)
            
            # Track generation start time
            generation_start_time = datetime.now()
            
            def update_progress(progress, message):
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
                # Force immediate UI update
                from PyQt6.QtCore import QCoreApplication
                QCoreApplication.processEvents()
                print(f"DEBUG: Modal progress update - {progress}%: {message}")
            
            def request_file_path():
                # Open file dialog to select where to save the video
                from PyQt6.QtWidgets import QFileDialog
                
                # Use the last output folder if available
                default_path = os.path.join(self.parent.get_last_video_output_folder() if hasattr(self.parent, 'get_last_video_output_folder') else getattr(self, 'last_output_folder', 'output'), 
                                          f"video_{datetime.now().strftime('%Y%m%d_%H%M%S')}.mp4")
                
                file_path, _ = QFileDialog.getSaveFileName(
                    dialog,
                    "Save Video As",
                    default_path,
                    "MP4 Files (*.mp4);;All Files (*)"
                )
                
                if file_path:
                    # Store the last output folder for future use
                    if hasattr(self.parent, 'update_last_video_output_folder'):
                        self.parent.update_last_video_output_folder(os.path.dirname(file_path))
                    else:
                        self.last_output_folder = os.path.dirname(file_path)
                    worker.set_output_file_path(file_path)
                else:
                    # User cancelled file selection
                    worker.cancel()
            
            def on_finished(success, result):
                if success:
                    # Extract video path and generation time from result
                    lines = result.split('\n')
                    video_path = lines[0] if lines else result
                    generation_time = lines[1] if len(lines) > 1 else ""
                    
                    # Create success message
                    message = f"Video has been saved to:\n{video_path}"
                    if generation_time:
                        message += f"\n\n{generation_time}"
                    
                    # Show success message using QMessageBox
                    
                    msg_box = QMessageBox(dialog)
                    msg_box.setWindowTitle("Video Generated Successfully!")
                    msg_box.setText(message)
                    msg_box.setIcon(QMessageBox.Icon.Information)
                    msg_box.setStandardButtons(QMessageBox.StandardButton.Ok)
                    
                    # Add View Video button if video exists
                    if os.path.exists(video_path):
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
                    
                    # Play completion sound
                    try:
                        import winsound
                        winsound.MessageBeep(winsound.MB_ICONASTERISK)
                    except:
                        pass  # Sound not available
                    
                    result = msg_box.exec()
                    
                    # Handle View Video button click
                    if result == QMessageBox.StandardButton.Ok:
                        dialog.accept()
                    else:
                        # View Video button was clicked
                        self.open_video_file(video_path)
                        dialog.accept()
                else:
                    # Show error message
                    self._create_readable_message_box("Video Generation Failed", f"Error: {result}", QMessageBox.Icon.Critical)
                
                dialog.accept()
            
            # Connect signals
            worker.progress_updated.connect(update_progress)
            worker.finished.connect(on_finished)
            worker.request_file_path.connect(request_file_path)
            cancel_btn.clicked.connect(worker.cancel)
            cancel_btn.clicked.connect(dialog.reject)
            
            # Start the worker thread
            worker.start()
            
            # Show the dialog
            dialog.exec()
            
        except Exception as e:
            print(f"DEBUG: Error in show_video_settings: {str(e)}")
            self._create_readable_message_box("Error", f"Failed to start video generation: {str(e)}", QMessageBox.Icon.Critical)
    
    def get_groups_data(self):
        """Get the current groups data"""
        # Save current group data first
        if self.active_group_index >= 0 and self.active_group_index < len(self.groups_data):
            self.save_current_group_data()
        
        return self.groups_data
    
    def open_video_file(self, file_path):
        """Open the generated video file with the default system player"""
        try:
            import subprocess
            import platform
            
            if platform.system() == "Windows":
                os.startfile(file_path)
            elif platform.system() == "Darwin":  # macOS
                subprocess.run(["open", file_path])
            else:  # Linux
                subprocess.run(["xdg-open", file_path])
                
        except Exception as e:
            print(f"DEBUG: Error opening video file: {e}")
            # Fallback: try to open the folder containing the file
            try:
                import subprocess
                folder_path = os.path.dirname(file_path)
                if platform.system() == "Windows":
                    os.startfile(folder_path)
                elif platform.system() == "Darwin":
                    subprocess.run(["open", folder_path])
                else:
                    subprocess.run(["xdg-open", folder_path])
            except:
                pass
