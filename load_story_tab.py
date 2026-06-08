from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QPushButton, 
                             QLabel, QLineEdit, QTextEdit, QFileDialog, QMessageBox)
from PyQt6.QtCore import QTimer
import os
import json
import re
from datetime import datetime

class LoadStoryTab(QWidget):
    """Tab for loading story from image folders"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.parent = parent
        self.folder_path_edit = None
        self.draft_name_edit = None
        self.preview_text = None
        self.create_draft_btn = None
        self.detected_groups = None
        self.setup_ui()
    
    def setup_ui(self):
        """Setup the load story tab UI"""
        layout = QVBoxLayout(self)
        
        # Title
        title = QLabel("Load Story from Image Folder")
        title.setStyleSheet("font-size: 18px; font-weight: bold; margin-bottom: 20px;")
        layout.addWidget(title)
        
        # Folder selection
        folder_layout = QHBoxLayout()
        folder_label = QLabel("Image Folder:")
        folder_layout.addWidget(folder_label)
        
        self.folder_path_edit = QLineEdit()
        self.folder_path_edit.setPlaceholderText("Select folder containing numbered images (e.g., a1.png, b2.jpg)")
        folder_layout.addWidget(self.folder_path_edit)
        
        self.browse_folder_btn = QPushButton("Browse...")
        self.browse_folder_btn.clicked.connect(self.browse_image_folder)
        folder_layout.addWidget(self.browse_folder_btn)
        
        layout.addLayout(folder_layout)
        
        # Draft name
        name_layout = QHBoxLayout()
        name_label = QLabel("Draft Name:")
        name_layout.addWidget(name_label)
        
        self.draft_name_edit = QLineEdit()
        self.draft_name_edit.setPlaceholderText("Enter a name for this draft")
        name_layout.addWidget(self.draft_name_edit)
        
        layout.addLayout(name_layout)
        
        # Preview area
        preview_label = QLabel("Detected Groups:")
        layout.addWidget(preview_label)
        
        self.preview_text = QTextEdit()
        self.preview_text.setMaximumHeight(200)
        self.preview_text.setReadOnly(True)
        self.preview_text.setPlaceholderText("Select a folder to see detected groups...")
        layout.addWidget(self.preview_text)
        
        # Create draft button
        self.create_draft_btn = QPushButton("Create Draft")
        self.create_draft_btn.setEnabled(False)
        self.create_draft_btn.clicked.connect(self.create_draft_from_folder)
        layout.addWidget(self.create_draft_btn)
        
        # Connect signals
        self.draft_name_edit.textChanged.connect(self.update_create_draft_button)
        
        layout.addStretch()
    
    def browse_image_folder(self):
        """Browse for image folder"""
        folder_path = QFileDialog.getExistingDirectory(
            self,
            "Select Image Folder",
            ""
        )
        
        if folder_path:
            self.folder_path_edit.setText(folder_path)
            self.analyze_image_folder(folder_path)
    
    def analyze_image_folder(self, folder_path):
        """Analyze the image folder and group images by prefix"""
        try:
            # Get all image files
            image_extensions = {'.png', '.jpg', '.jpeg', '.gif', '.bmp', '.tiff', '.webp'}
            files = [f for f in os.listdir(folder_path) 
                    if os.path.isfile(os.path.join(folder_path, f)) and 
                    os.path.splitext(f)[1].lower() in image_extensions]
            
            # Group files by prefix (letter)
            groups = {}
            for filename in files:
                # Match pattern like a1.png, b2.jpg, etc.
                match = re.match(r'^([a-zA-Z])(\d+)\.', filename)
                if match:
                    prefix = match.group(1).lower()
                    number = int(match.group(2))
                    
                    if prefix not in groups:
                        groups[prefix] = []
                    groups[prefix].append((number, filename))
            
            # Sort groups by prefix and images by number
            sorted_groups = {}
            for prefix in sorted(groups.keys()):
                sorted_groups[prefix] = sorted(groups[prefix], key=lambda x: x[0])
            
            # Try to load script text from Script.txt file for preview
            script_texts = []
            script_file_path = os.path.join(folder_path, "Script.txt")
            if os.path.exists(script_file_path):
                # Try different encodings to handle various file formats
                encodings_to_try = ['utf-8', 'utf-8-sig', 'cp1252', 'iso-8859-1', 'latin-1']
                file_read_successfully = False
                
                for encoding in encodings_to_try:
                    try:
                        with open(script_file_path, 'r', encoding=encoding) as f:
                            lines = f.readlines()
                            for line in lines:
                                line = line.strip()
                                if line.startswith("Text: "):
                                    # Extract text after "Text: "
                                    text = line[6:].strip()
                                    script_texts.append(text)
                        file_read_successfully = True
                        print(f"Successfully read Script.txt using {encoding} encoding")
                        break
                    except Exception as e:
                        print(f"Failed to read Script.txt with {encoding} encoding: {e}")
                        continue
                
                if not file_read_successfully:
                    print(f"Warning: Could not read Script.txt with any encoding")
            
            # Update preview
            preview_text = "Detected Groups:\n\n"
            
            # Check if VideoStart.png exists and add it to preview
            video_start_path = os.path.join(os.getcwd(), "VideoStart.png")
            if os.path.exists(video_start_path):
                preview_text += "Group 1 (VideoStart.png):\n"
                preview_text += "  - VideoStart.png\n"
                preview_text += "  Text: 'Another crypto story from 12 secret words'\n\n"
            
            for i, (prefix, images) in enumerate(sorted_groups.items(), 1):
                group_number = i + (1 if os.path.exists(video_start_path) else 0)
                preview_text += f"Group {group_number} ({prefix}):\n"
                for number, filename in images:
                    preview_text += f"  - {filename}\n"
                
                # Add script text if available
                if i <= len(script_texts):
                    preview_text += f"  Text: '{script_texts[i - 1]}'\n"
                else:
                    preview_text += f"  Text: 'Group {i}'\n"
                preview_text += "\n"
            
            # Add final VideoStart.png group to preview
            if os.path.exists(video_start_path):
                final_group_number = len(sorted_groups) + (2 if os.path.exists(video_start_path) else 0)
                preview_text += f"Group {final_group_number} (VideoStart.png):\n"
                preview_text += "  - VideoStart.png\n"
                preview_text += "  Text: 'Another crypto story from 12 secret words'\n\n"
            
            self.preview_text.setText(preview_text)
            
            # Store the groups data for later use
            self.detected_groups = sorted_groups
            
            # Enable create draft button if we have groups and a draft name
            self.update_create_draft_button()
            
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to analyze folder: {str(e)}")
    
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
        
        # Add VideoStart.png as the first group if it exists
        video_start_path = os.path.join(os.getcwd(), "VideoStart.png")
        if os.path.exists(video_start_path):
            # Create first group with VideoStart.png
            first_group_data = {
                'images': [video_start_path],
                'text': 'Another crypto story from 12 secret words',
                'font': 'Arial',
                'font_size': 80,
                'line_spacing': 1.2
            }
            groups_data.append(first_group_data)
        
        # Try to load script text from Script.txt file
        script_texts = []
        script_file_path = os.path.join(folder_path, "Script.txt")
        if os.path.exists(script_file_path):
            # Try different encodings to handle various file formats
            encodings_to_try = ['utf-8', 'utf-8-sig', 'cp1252', 'iso-8859-1', 'latin-1']
            file_read_successfully = False
            
            for encoding in encodings_to_try:
                try:
                    with open(script_file_path, 'r', encoding=encoding) as f:
                        lines = f.readlines()
                        for line in lines:
                            line = line.strip()
                            if line.startswith("Text: "):
                                # Extract text after "Text: "
                                text = line[6:].strip()
                                script_texts.append(text)
                    file_read_successfully = True
                    print(f"Successfully read Script.txt using {encoding} encoding")
                    break
                except Exception as e:
                    print(f"Failed to read Script.txt with {encoding} encoding: {e}")
                    continue
            
            if not file_read_successfully:
                print(f"Warning: Could not read Script.txt with any encoding")
        
        # Add the detected groups from the folder
        for i, (prefix, images) in enumerate(self.detected_groups.items(), 1):
            # Get full paths for images
            image_paths = [os.path.join(folder_path, filename) for number, filename in images]
            
            # Get text for this group from script, or use default
            group_text = f'Group {i}'
            if i <= len(script_texts):
                group_text = script_texts[i - 1]
            
            # Create group data
            group_data = {
                'images': image_paths,
                'text': group_text,
                'font': 'Arial',
                'font_size': 80,
                'line_spacing': 1.2
            }
            
            groups_data.append(group_data)
        
        # Add VideoStart.png as the last group if it exists
        if os.path.exists(video_start_path):
            # Create last group with VideoStart.png
            last_group_data = {
                'images': [video_start_path],
                'text': 'Another crypto story from 12 secret words',
                'font': 'Arial',
                'font_size': 80,
                'line_spacing': 1.2
            }
            groups_data.append(last_group_data)
        
        # Create draft data
        draft_data = {
            'name': draft_name,
            'groups': groups_data,
            'created_date': datetime.now().isoformat()
        }
        
        # Save draft to drafts folder
        drafts_dir = "drafts"
        if hasattr(self.parent, 'get_drafts_folder'):
            drafts_dir = self.parent.get_drafts_folder()
        
        if not os.path.exists(drafts_dir):
            os.makedirs(drafts_dir)
        
        # Create filename from draft name
        safe_name = "".join(c for c in draft_name if c.isalnum() or c in (' ', '-', '_')).rstrip()
        safe_name = safe_name.replace(' ', '_')
        filename = f"{safe_name}.json"
        file_path = os.path.join(drafts_dir, filename)
        
        # Save the draft
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(draft_data, f, indent=2, ensure_ascii=False)
        
        # Show success message
        video_start_included = os.path.exists(video_start_path) if 'video_start_path' in locals() else False
        original_groups = len(self.detected_groups)
        total_groups = len(groups_data)
        
        message = f"Draft '{draft_name}' created successfully!\n\n"
        message += f"Groups: {total_groups}\n"
        if video_start_included:
            message += f"  - {original_groups} groups from folder\n"
            message += f"  - 2 VideoStart.png groups (first and last)\n"
        message += f"Total images: {sum(len(g['images']) for g in groups_data)}\n\n"
        message += f"The draft has been automatically loaded and replaced your current work."
        
        QMessageBox.information(self, "Draft Created", message)
        
        # Automatically load the draft to replace current work
        if hasattr(self.parent, 'load_draft_file'):
            self.parent.load_draft_file(file_path)
        
        # Clear the form
        self.folder_path_edit.clear()
        self.draft_name_edit.clear()
        self.preview_text.clear()
        self.create_draft_btn.setEnabled(False)
        if hasattr(self, 'detected_groups'):
            delattr(self, 'detected_groups')
