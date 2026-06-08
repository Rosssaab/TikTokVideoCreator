"""
Image Group Widget for Desktop Video Uploader Application
"""

import os
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QPushButton, 
                             QLabel, QTextEdit, QListWidget, QListWidgetItem,
                             QFrame, QFileDialog, QMessageBox, QComboBox, QSlider, QSizePolicy, QCheckBox,
                             QColorDialog)
from PyQt6.QtCore import pyqtSignal, Qt, QSize, QPoint
from PyQt6.QtGui import QPixmap, QIcon, QDragEnterEvent, QDropEvent, QTextCharFormat, QColor, QFont, QFontMetrics


NUM_TEXT_BOXES = 2
DEFAULT_TEXT_ALIGN = "center"
DEFAULT_TEXT_COLOR = "#FFFFFF"


def _default_text_box() -> dict:
    return _default_text_boxes()[0]


def _default_text_boxes() -> list[dict]:
    return [
        {"x": 0.05, "y": 0.68, "w": 0.9, "h": 0.28},
        {"x": 0.05, "y": 0.05, "w": 0.9, "h": 0.18},
    ]


def _normalize_texts_boxes(data: dict) -> tuple[list[str], list[dict]]:
    texts = data.get("texts")
    if texts is None:
        texts = [data.get("text", ""), data.get("text2", "")]
    texts = list(texts) + [""] * NUM_TEXT_BOXES
    texts = texts[:NUM_TEXT_BOXES]
    boxes = data.get("text_boxes")
    if boxes is None:
        defaults = _default_text_boxes()
        boxes = [dict(data.get("text_box", defaults[0])), dict(data.get("text_box2", defaults[1]))]
    boxes = [dict(b) for b in boxes] + [dict(_default_text_boxes()[i]) for i in range(len(boxes), NUM_TEXT_BOXES)]
    boxes = boxes[:NUM_TEXT_BOXES]
    return texts, boxes


class ImageGroupWidget(QWidget):
    """Widget for managing an image group with images and text"""
    
    data_changed = pyqtSignal()
    image_selected = pyqtSignal(str)  # Signal emitted when an image is selected
    font_changed = pyqtSignal(str)  # Signal emitted when font is changed
    
    def __init__(self, group_number=1, parent=None):
        super().__init__(parent)
        self.group_number = group_number
        self.images = []
        self.text = ""
        self.font = "Arial"  # Default font
        self.font_size = 32  # Default font size (reduced to fit new 40px maximum)
        self.font_bold = True
        self.text_align = DEFAULT_TEXT_ALIGN
        self.text_color = DEFAULT_TEXT_COLOR
        self.line_spacing = 1.2  # Default line spacing multiplier
        self._validating_text = False
        self._loading_overlay = False
        self._block_list_signals = False
        self.selected_image_index = 0  # Track which image is selected
        self._default_crop = {"left": 0.0, "top": 0.0, "right": 1.0, "bottom": 1.0}
        self.image_crop = dict(self._default_crop)
        self.image_crops = {}
        self.image_overlays = {}  # path -> texts, font, crop, text_boxes per image
        self.text_boxes = _default_text_boxes()
        self.text_box = self.text_boxes[0]
        self.active_text_index = 0
        
        # Spell checking and text overflow detection
        self.spell_checker = None
        self.text_overflow_warning = False
        self.spelling_errors = []

        
        # Explicitly ensure this is not a window
        self.setWindowFlags(Qt.WindowType.Widget)
        
        print(f"DEBUG: ImageGroupWidget {group_number} created with font_size={self.font_size}, line_spacing={self.line_spacing}")
        print(f"DEBUG: Widget ID: {id(self)}")
        print(f"DEBUG: Widget parent: {self.parent()}")
        print(f"DEBUG: Widget is window: {self.isWindow()}")
        print(f"DEBUG: Widget window flags: {self.windowFlags()}")
        
        self.setup_ui()
        
        # Initialize spell checker
        self.initialize_spell_checker()
        
    def setup_ui(self):
        """Setup the user interface"""
        print(f"DEBUG: Setting up UI for ImageGroupWidget {self.group_number}")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(10)
        
        # Group header
        self.header = QLabel(f"Image group #{self.group_number}")
        self.header.setStyleSheet("""
            QLabel {
                font-weight: bold;
                font-size: 14px;
                color: #333;
                padding: 5px;
                background-color: #f0f0f0;
                border-radius: 5px;
            }
        """)
        layout.addWidget(self.header)

        columns_layout = QHBoxLayout()
        columns_layout.setSpacing(12)
        left_column = QVBoxLayout()
        left_column.setSpacing(8)
        right_column = QVBoxLayout()
        right_column.setSpacing(8)

        self.create_drop_area(left_column)
        self.create_text_content_column(left_column)
        self.create_text_style_column(right_column)
        self.create_images_list(right_column)

        left_wrap = QWidget()
        left_wrap.setLayout(left_column)
        right_wrap = QWidget()
        right_wrap.setLayout(right_column)
        left_wrap.setMinimumWidth(300)
        right_wrap.setMinimumWidth(300)

        columns_layout.addWidget(left_wrap, 1)
        columns_layout.addWidget(right_wrap, 1)
        layout.addLayout(columns_layout, 1)
        
        # Style the widget
        self.setStyleSheet("""
            QWidget {
                border: 2px solid #ddd;
                border-radius: 8px;
                background-color: white;
            }
        """)
        
    def create_drop_area(self, parent_layout):
        """Create the drop images area"""
        drop_frame = QFrame()
        drop_frame.setStyleSheet("""
            QFrame {
                border: 2px dashed #ccc;
                border-radius: 5px;
                background-color: #fafafa;
                min-height: 80px;
                width: 100%;
            }
            QFrame:hover {
                border-color: #2196F3;
                background-color: #f0f8ff;
            }
        """)
        
        # Set size policy to expand horizontally and set minimum width
        drop_frame.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        
        drop_layout = QVBoxLayout(drop_frame)
        drop_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        # Drop label
        drop_label = QLabel("Drop images here")
        drop_label.setStyleSheet("""
            QLabel {
                color: #666;
                font-size: 12px;
                font-weight: bold;
            }
        """)
        drop_layout.addWidget(drop_label)
        
        # Add images button
        add_btn = QPushButton("Add Images")
        add_btn.setStyleSheet("""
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
        add_btn.clicked.connect(self.add_images)
        drop_layout.addWidget(add_btn)
        
        # Enable drag and drop
        drop_frame.setAcceptDrops(True)
        drop_frame.dragEnterEvent = self.drag_enter_event
        drop_frame.dropEvent = self.drop_event
        
        parent_layout.addWidget(drop_frame)
        
    def _text_group_frame(self) -> QFrame:
        text_group = QFrame()
        text_group.setStyleSheet("""
            QFrame {
                border: 1px solid #ddd;
                border-radius: 5px;
                background-color: white;
                padding: 5px;
            }
        """)
        return text_group

    def create_text_content_column(self, parent_layout):
        """Text entry: header, Text 1/2 toggle, and text editor."""
        text_group = self._text_group_frame()
        text_layout = QVBoxLayout(text_group)

        text_header_layout = QHBoxLayout()
        text_label = QLabel("Enter Text Here (per image)")
        text_label.setStyleSheet("""
            QLabel {
                color: #333;
                font-weight: bold;
                font-size: 16px;
            }
        """)
        text_header_layout.addWidget(text_label)
        text_header_layout.addStretch()

        paste_btn = QPushButton("Paste")
        paste_btn.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50;
                color: white;
                border: none;
                padding: 5px 12px;
                border-radius: 4px;
                font-size: 11px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #45a049;
            }
        """)
        paste_btn.clicked.connect(self.paste_text)
        text_header_layout.addWidget(paste_btn)
        text_layout.addLayout(text_header_layout)

        text_hint = QLabel("Text saves when you switch images or text boxes. Use Text 1 / Text 2 for two overlays.")
        text_hint.setStyleSheet("color: #666; font-size: 11px;")
        text_hint.setWordWrap(True)
        text_layout.addWidget(text_hint)

        text_box_layout = QHBoxLayout()
        self.btn_text_box_1 = QPushButton("Text 1")
        self.btn_text_box_2 = QPushButton("Text 2")
        for i, btn in enumerate((self.btn_text_box_1, self.btn_text_box_2)):
            btn.setCheckable(True)
            btn.setStyleSheet("""
                QPushButton { padding: 4px 12px; border-radius: 4px; font-size: 11px; }
                QPushButton:checked { background-color: #2196F3; color: white; font-weight: bold; }
            """)
            btn.clicked.connect(lambda checked, idx=i: self.set_active_text_box(idx))
            text_box_layout.addWidget(btn)
        self.btn_text_box_1.setChecked(True)
        text_box_layout.addStretch()
        text_layout.addLayout(text_box_layout)

        self.text_edit = QTextEdit()
        self.text_edit.setPlaceholderText("Enter text to overlay on images...")
        self.text_edit.setStyleSheet("""
            QTextEdit {
                border: 1px solid #ccc;
                border-radius: 4px;
                padding: 5px;
                font-size: 18px;
                line-height: 1.2;
            }
            QTextEdit::placeholder {
                font-size: 18px;
                color: #999;
            }
        """)
        document = self.text_edit.document()
        document.setDocumentMargin(0)
        self.text_edit.setLineWrapMode(QTextEdit.LineWrapMode.WidgetWidth)
        self.text_edit.setMinimumHeight(80)
        self.text_edit.setMaximumHeight(220)
        self.text_edit.textChanged.connect(self.on_text_changed)
        text_layout.addWidget(self.text_edit, 1)

        parent_layout.addWidget(text_group, 1)

    def create_text_style_column(self, parent_layout):
        """Font, spacing, alignment, and color controls."""
        style_group = self._text_group_frame()
        text_layout = QVBoxLayout(style_group)

        style_title = QLabel("Text Style")
        style_title.setStyleSheet("color: #333; font-weight: bold; font-size: 14px;")
        text_layout.addWidget(style_title)

        font_row = QHBoxLayout()
        font_label = QLabel("Font:")
        font_label.setStyleSheet("color: #666; font-size: 11px;")
        font_row.addWidget(font_label)

        self.font_combo = QComboBox()
        self.font_combo.addItems([
            # Popular System Fonts
            "Arial", "Helvetica", "Times New Roman", "Courier New", "Georgia", "Verdana", "Impact", "Comic Sans MS",
            
            # Modern Sans-Serif Fonts
            "Segoe UI", "Calibri", "Candara", "Corbel", "Consolas", "Tahoma", "Trebuchet MS", "Lucida Sans",
            
            # Professional Fonts
            "Garamond", "Baskerville", "Palatino", "Bookman", "Century Gothic", "Futura", "Optima", "Myriad Pro",
            
            # Display & Decorative Fonts
            "Bodoni MT", "Brush Script MT", "Chalkboard", "Copperplate", "Didot", "Futura", "Gill Sans", "Hoefler Text",
            
            # Modern Web Fonts
            "Open Sans", "Roboto", "Lato", "Source Sans Pro", "Ubuntu", "PT Sans", "Noto Sans", "Montserrat",
            
            # Serif Fonts
            "Baskerville", "Cambria", "Constantia", "Crimson Text", "Droid Serif", "EB Garamond", "Libre Baskerville", "Merriweather",
            
            # Monospace Fonts
            "Consolas", "Courier", "DejaVu Sans Mono", "Fira Code", "Inconsolata", "Liberation Mono", "Menlo", "Monaco",
            
            # Handwriting & Script Fonts
            "Bradley Hand", "Brush Script", "Comic Sans MS", "Lucida Handwriting", "Monotype Corsiva", "Papyrus", "Segoe Script", "Viner Hand ITC",
            
            # Bold & Impact Fonts
            "Impact", "Arial Black", "Franklin Gothic", "Haettenschweiler", "Stencil", "Copperplate Gothic", "Rockwell", "Tw Cen MT",
            
            # Clean & Minimal Fonts
            "Century Gothic", "Futura", "Gill Sans", "Helvetica Neue", "Proxima Nova", "San Francisco", "System", "SF Pro Display"
        ])
        self.font_combo.setCurrentText(self.font)
        self.font_combo.setStyleSheet("""
            QComboBox {
                border: 1px solid #ccc;
                border-radius: 3px;
                padding: 2px 5px;
                font-size: 10px;
                min-width: 100px;
            }
        """)
        self.font_combo.currentTextChanged.connect(self.on_font_changed)
        font_row.addWidget(self.font_combo, 1)
        text_layout.addLayout(font_row)

        size_row = QHBoxLayout()
        size_label = QLabel("Size:")
        size_label.setStyleSheet("color: #666; font-size: 11px;")
        size_row.addWidget(size_label)
        
        self.font_size_slider = QSlider(Qt.Orientation.Horizontal)
        self.font_size_slider.setMinimum(8)
        self.font_size_slider.setMaximum(60)  # Increased maximum to 60px
        
        # Ensure current font size doesn't exceed new maximum
        if self.font_size > 40:
            self.font_size = 40
            print(f"DEBUG: Adjusted font size from {self.font_size} to 40 to fit new maximum")
        
        self.font_size_slider.setValue(self.font_size)
        self.font_size_slider.setTickPosition(QSlider.TickPosition.TicksBelow)
        self.font_size_slider.setTickInterval(10)
        self.font_size_slider.setMinimumWidth(120)  # Slightly smaller width to fit better
        self.font_size_slider.setMaximumHeight(35)  # Slightly smaller height
        self.font_size_slider.setStyleSheet("""
            QSlider::groove:horizontal {
                border: 2px solid #ccc;
                height: 8px;
                background: #f0f0f0;
                border-radius: 4px;
            }
            QSlider::handle:horizontal {
                background: #2196F3;
                background-color: #2196F3;
                border: 2px solid #1976D2;
                width: 16px;
                height: 16px;
                margin: -4px 0;
                border-radius: 8px;
            }
            QSlider::handle:horizontal:hover {
                background: #1976D2;
                border-color: #1565C0;
            }
            QSlider::sub-page:horizontal {
                background: #2196F3;
                border-radius: 4px;
            }
        """)
        self.font_size_slider.valueChanged.connect(self.on_font_size_changed)
        size_row.addWidget(self.font_size_slider, 1)

        self.font_size_label = QLabel(f"{self.font_size}")
        self.font_size_label.setStyleSheet("color: #666; font-size: 11px; min-width: 30px;")
        size_row.addWidget(self.font_size_label)

        self.bold_checkbox = QCheckBox("Bold")
        self.bold_checkbox.setChecked(self.font_bold)
        self.bold_checkbox.setStyleSheet("font-size: 11px;")
        self.bold_checkbox.toggled.connect(self.on_bold_changed)
        size_row.addWidget(self.bold_checkbox)
        text_layout.addLayout(size_row)

        spacing_layout = QHBoxLayout()
        spacing_label = QLabel("Spacing:")
        spacing_label.setStyleSheet("color: #666; font-size: 11px;")
        spacing_layout.addWidget(spacing_label)
        
        self.line_spacing_slider = QSlider(Qt.Orientation.Horizontal)
        self.line_spacing_slider.setMinimum(8)  # 0.8
        self.line_spacing_slider.setMaximum(25)  # 2.5
        self.line_spacing_slider.setValue(int(self.line_spacing * 10))  # Convert to integer (1.2 -> 12)
        self.line_spacing_slider.setTickPosition(QSlider.TickPosition.TicksBelow)
        self.line_spacing_slider.setTickInterval(5)
        self.line_spacing_slider.setMinimumWidth(120)  # Same width as font size slider
        self.line_spacing_slider.setMaximumHeight(35)
        self.line_spacing_slider.setStyleSheet("""
            QSlider::groove:horizontal {
                border: 2px solid #ccc;
                height: 8px;
                background: #f0f0f0;
                border-radius: 4px;
            }
            QSlider::handle:horizontal {
                background: #FF9800;
                background-color: #FF9800;
                border: 2px solid #F57C00;
                width: 16px;
                height: 16px;
                margin: -4px 0;
                border-radius: 8px;
            }
            QSlider::handle:horizontal:hover {
                background: #F57C00;
                border-color: #E65100;
            }
            QSlider::sub-page:horizontal {
                background: #FF9800;
                border-radius: 4px;
            }
        """)
        self.line_spacing_slider.valueChanged.connect(self.on_line_spacing_changed)
        spacing_layout.addWidget(self.line_spacing_slider)
        
        # Line spacing value label
        self.line_spacing_label = QLabel(f"{self.line_spacing:.1f}")
        self.line_spacing_label.setStyleSheet("""
            QLabel {
                color: #666;
                font-size: 11px;
                margin-left: 5px;
                min-width: 30px;
            }
        """)
        spacing_layout.addWidget(self.line_spacing_label, 0)
        spacing_layout.addStretch()
        text_layout.addLayout(spacing_layout)

        align_row = QHBoxLayout()
        align_label = QLabel("Align:")
        align_label.setStyleSheet("color: #666; font-size: 11px;")
        align_row.addWidget(align_label)
        self.align_combo = QComboBox()
        self.align_combo.addItems(["Left", "Center", "Right"])
        self.align_combo.setCurrentText("Center")
        self.align_combo.setStyleSheet("font-size: 10px; min-width: 72px;")
        self.align_combo.currentTextChanged.connect(self.on_align_changed)
        align_row.addWidget(self.align_combo, 1)
        text_layout.addLayout(align_row)

        color_row = QHBoxLayout()
        color_label = QLabel("Color:")
        color_label.setStyleSheet("color: #666; font-size: 11px;")
        color_row.addWidget(color_label)
        self.color_swatch = QLabel()
        self.color_swatch.setFixedSize(26, 22)
        self.color_swatch.setToolTip("Current text color")
        self._update_color_swatch()
        color_row.addWidget(self.color_swatch)
        self.color_btn = QPushButton("Choose…")
        self.color_btn.setStyleSheet("font-size: 10px; padding: 2px 8px;")
        self.color_btn.clicked.connect(self.pick_text_color)
        color_row.addWidget(self.color_btn)
        color_row.addStretch()
        text_layout.addLayout(color_row)

        text_layout.addStretch()
        parent_layout.addWidget(style_group)
        
    def create_images_list(self, parent_layout):
        """Create the images list area"""
        images_group = QFrame()
        images_group.setStyleSheet("""
            QFrame {
                border: 1px solid #ddd;
                border-radius: 5px;
                background-color: white;
                padding: 5px;
            }
        """)
        
        images_layout = QVBoxLayout(images_group)
        
        # Images label
        images_label = QLabel(f"Images ({len(self.images)})")
        images_label.setStyleSheet("""
            QLabel {
                color: #333;
                font-weight: bold;
                font-size: 12px;
            }
        """)
        images_label.setToolTip("Drag and drop images to rearrange their order")
        self.images_count_label = images_label
        images_layout.addWidget(images_label)
        
        # Create horizontal layout for images list and reorder buttons
        images_controls_layout = QHBoxLayout()
        
        # Images list
        self.images_list = QListWidget()
        self.images_list.setMaximumHeight(340)
        self.images_list.setStyleSheet("""
            QListWidget {
                border: 1px solid #ccc;
                border-radius: 4px;
                background-color: white;
            }
            QListWidget::item {
                padding: 8px;
                margin: 2px;
                border: 1px solid #e0e0e0;
                border-radius: 4px;
                background-color: #f8f8f8;
            }
            QListWidget::item:hover {
                background-color: #e8f4fd;
                border-color: #2196F3;
            }
            QListWidget::item:selected {
                background-color: #2196F3;
                color: white;
                border-color: #1976D2;
            }
            QListWidget::item:alternate {
                background-color: #f0f0f0;
            }
        """)
        
        # Disable drag and drop since we're using buttons instead
        self.images_list.setDragDropMode(QListWidget.DragDropMode.NoDragDrop)
        self.images_list.setIconSize(QSize(100, 100))  # Set larger icon size for thumbnails
        
        # Connect selection change signal
        self.images_list.currentRowChanged.connect(self.on_image_selected)
        self.images_list.verticalScrollBar().valueChanged.connect(self._on_images_list_scrolled)

        self.images_list.setToolTip(
            "Scroll or click to preview an image; use arrow buttons to reorder"
        )
        
        images_controls_layout.addWidget(self.images_list)
        
        # Create vertical layout for reorder buttons
        reorder_buttons_layout = QVBoxLayout()
        reorder_buttons_layout.setSpacing(5)
        
        # Up button
        self.move_up_btn = QPushButton("↑")
        self.move_up_btn.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50;
                color: white;
                border: none;
                padding: 8px 12px;
                border-radius: 4px;
                font-size: 16px;
                font-weight: bold;
                min-width: 40px;
                max-width: 40px;
            }
            QPushButton:hover {
                background-color: #45a049;
            }
            QPushButton:pressed {
                background-color: #3d8b40;
            }
            QPushButton:disabled {
                background-color: #cccccc;
                color: #666666;
            }
        """)
        self.move_up_btn.setToolTip("Move selected image up")
        self.move_up_btn.clicked.connect(self.move_image_up)
        reorder_buttons_layout.addWidget(self.move_up_btn)
        
        # Down button
        self.move_down_btn = QPushButton("↓")
        self.move_down_btn.setStyleSheet("""
            QPushButton {
                background-color: #2196F3;
                color: white;
                border: none;
                padding: 8px 12px;
                border-radius: 4px;
                font-size: 16px;
                font-weight: bold;
                min-width: 40px;
                max-width: 40px;
            }
            QPushButton:hover {
                background-color: #1976D2;
            }
            QPushButton:pressed {
                background-color: #1565C0;
            }
            QPushButton:disabled {
                background-color: #cccccc;
                color: #666666;
            }
        """)
        self.move_down_btn.setToolTip("Move selected image down")
        self.move_down_btn.clicked.connect(self.move_image_down)
        reorder_buttons_layout.addWidget(self.move_down_btn)
        
        # Add stretch to push buttons to top
        reorder_buttons_layout.addStretch()
        
        images_controls_layout.addLayout(reorder_buttons_layout)
        images_layout.addLayout(images_controls_layout)
        
        # Remove image button
        remove_btn = QPushButton("Remove Selected Image")
        remove_btn.setStyleSheet("""
            QPushButton {
                background-color: #f44336;
                color: white;
                border: none;
                padding: 6px 12px;
                border-radius: 4px;
                font-size: 11px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #da190b;
            }
        """)
        remove_btn.clicked.connect(self.remove_selected_image)
        images_layout.addWidget(remove_btn)
        
        parent_layout.addWidget(images_group)
        
    def drag_enter_event(self, event):
        """Handle drag enter event"""
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
            
    def drop_event(self, event):
        """Handle drop event"""
        urls = event.mimeData().urls()
        for url in urls:
            if url.isLocalFile():
                file_path = url.toLocalFile()
                if self.is_image_file(file_path):
                    self.add_image_file(file_path)
                else:
                    QMessageBox.warning(self, "Invalid File", f"{file_path} is not a valid image file.")
        event.acceptProposedAction()
        
    def is_image_file(self, file_path):
        """Check if file is a valid image"""
        image_extensions = {'.jpg', '.jpeg', '.png', '.bmp', '.gif', '.tiff', '.webp'}
        return os.path.splitext(file_path.lower())[1] in image_extensions
        
    def add_images(self):
        """Open file dialog to add images"""
        file_dialog = QFileDialog()
        file_dialog.setFileMode(QFileDialog.FileMode.ExistingFiles)
        file_dialog.setNameFilter("Images (*.jpg *.jpeg *.png *.bmp *.gif *.tiff *.webp)")
        
        if file_dialog.exec():
            files = file_dialog.selectedFiles()
            for file_path in files:
                self.add_image_file(file_path)
                
    def add_image_file(self, file_path):
        """Add a single image file"""
        if file_path not in self.images:
            self.images.append(file_path)
            self.image_overlays[file_path] = self._make_default_overlay()
            self.image_crops[file_path] = dict(self._default_crop)
            self.update_images_list()
            self.data_changed.emit()
            
    def remove_selected_image(self):
        """Remove the selected image from the list"""
        current_row = self.images_list.currentRow()
        if current_row >= 0 and current_row < len(self.images):
            removed = self.images[current_row]
            del self.images[current_row]
            self.image_crops.pop(removed, None)
            self.image_overlays.pop(removed, None)
            self.update_images_list()
            self.data_changed.emit()
            
    def _current_image_path(self) -> str:
        row = self.images_list.currentRow()
        if 0 <= row < len(self.images):
            self.selected_image_index = row
            return self.images[row]
        if 0 <= self.selected_image_index < len(self.images):
            return self.images[self.selected_image_index]
        return ""

    def _stash_active_text_for(self, image_path: str) -> None:
        if not image_path:
            return
        overlay = dict(self.image_overlays.get(image_path, self._make_default_overlay()))
        texts, boxes = _normalize_texts_boxes(overlay)
        texts[self.active_text_index] = self.text_edit.toPlainText()
        overlay["texts"] = texts
        overlay["text_boxes"] = [dict(b) for b in self.text_boxes]
        overlay["text"] = texts[0]
        overlay["text_box"] = dict(boxes[0])
        overlay["text2"] = texts[1]
        overlay["text_box2"] = dict(boxes[1])
        self.image_overlays[image_path] = overlay

    def _stash_active_text(self) -> None:
        path = self._image_path_at(self.selected_image_index)
        if path:
            self._stash_active_text_for(path)

    def _image_path_at(self, row: int) -> str:
        if 0 <= row < len(self.images):
            return self.images[row]
        return ""

    def _save_image_overlay_for(self, image_path: str) -> None:
        if not image_path:
            return
        self._stash_active_text_for(image_path)
        overlay = dict(self.image_overlays.get(image_path, self._make_default_overlay()))
        texts, boxes = _normalize_texts_boxes(overlay)
        overlay.update({
            "texts": texts,
            "text_boxes": [dict(b) for b in self.text_boxes],
            "text": texts[0],
            "text_box": dict(boxes[0]),
            "text2": texts[1],
            "text_box2": dict(boxes[1]),
            "font": self.font,
            "font_size": self.font_size,
            "line_spacing": self.line_spacing,
            "font_bold": self.font_bold,
            "text_align": self.text_align,
            "text_color": self.text_color,
            "image_crop": dict(self.image_crop),
        })
        self.image_overlays[image_path] = overlay
        self.image_crops[image_path] = dict(self.image_crop)
        self.text = texts[0]
        self._refresh_image_list_item(image_path)

    def _make_default_overlay(self) -> dict:
        boxes = _default_text_boxes()
        return {
            "texts": ["", ""],
            "text_boxes": [dict(b) for b in boxes],
            "text": "",
            "text2": "",
            "text_box": dict(boxes[0]),
            "text_box2": dict(boxes[1]),
            "font": self.font,
            "font_size": self.font_size,
            "line_spacing": self.line_spacing,
            "font_bold": self.font_bold,
            "text_align": self.text_align,
            "text_color": self.text_color,
            "image_crop": dict(self._default_crop),
        }

    def get_image_overlay(self, image_path: str | None = None) -> dict:
        path = image_path or self._current_image_path()
        if path and path in self.image_overlays:
            return dict(self.image_overlays[path])
        return self._make_default_overlay()

    def _save_current_image_overlay(self) -> None:
        path = self._current_image_path()
        if not path:
            return
        self._save_image_overlay_for(path)

    def set_active_text_box(self, index: int) -> None:
        index = max(0, min(NUM_TEXT_BOXES - 1, index))
        if index == self.active_text_index:
            return
        path = self._image_path_at(self.selected_image_index)
        if path:
            self._stash_active_text_for(path)
        self.active_text_index = index
        overlay = self.get_image_overlay()
        texts, _ = _normalize_texts_boxes(overlay)
        self.text_edit.blockSignals(True)
        try:
            self.text_edit.setPlainText(texts[index])
            self.text = texts[0]
        finally:
            self.text_edit.blockSignals(False)
        self.btn_text_box_1.setChecked(index == 0)
        self.btn_text_box_2.setChecked(index == 1)
        self.adjust_text_area_height()
        self.data_changed.emit()
        if hasattr(self.parent, 'update_preview'):
            self.parent.update_preview()

    def _apply_image_overlay(self, image_path: str) -> None:
        overlay = self.get_image_overlay(image_path)
        texts, boxes = _normalize_texts_boxes(overlay)
        overlay["texts"] = texts
        overlay["text_boxes"] = boxes
        self.image_overlays[image_path] = dict(overlay)
        self._loading_overlay = True
        try:
            self.text_edit.blockSignals(True)
            self.texts = texts
            self.text_boxes = [dict(b) for b in boxes]
            self.text_box = self.text_boxes[0]
            self.text = texts[0]
            active = max(0, min(NUM_TEXT_BOXES - 1, self.active_text_index))
            self.text_edit.setPlainText(texts[active])
            self.font = overlay.get("font", self.font)
            self.font_combo.setCurrentText(self.font)
            self.font_size = overlay.get("font_size", self.font_size)
            self.font_size_slider.setValue(self.font_size)
            self.font_size_label.setText(f"{self.font_size}")
            self.line_spacing = overlay.get("line_spacing", self.line_spacing)
            self.line_spacing_slider.setValue(int(self.line_spacing * 10))
            self.line_spacing_label.setText(f"{self.line_spacing:.1f}")
            self.font_bold = overlay.get("font_bold", self.font_bold)
            if hasattr(self, "bold_checkbox"):
                self.bold_checkbox.setChecked(self.font_bold)
            self.text_align = overlay.get("text_align", DEFAULT_TEXT_ALIGN)
            self.text_color = overlay.get("text_color", DEFAULT_TEXT_COLOR)
            if hasattr(self, "align_combo"):
                align_label = {"left": "Left", "center": "Center", "right": "Right"}.get(
                    self.text_align.lower(), "Center"
                )
                self.align_combo.blockSignals(True)
                self.align_combo.setCurrentText(align_label)
                self.align_combo.blockSignals(False)
            self._update_color_swatch()
            self.image_crop = dict(overlay.get("image_crop", self._default_crop))
            self.btn_text_box_1.setChecked(active == 0)
            self.btn_text_box_2.setChecked(active == 1)
            self.adjust_text_area_height()
        finally:
            self.text_edit.blockSignals(False)
            self._loading_overlay = False

    def get_image_crop(self, image_path: str | None = None) -> dict:
        return dict(self.get_image_overlay(image_path).get("image_crop", self._default_crop))

    def set_image_crop(self, crop: dict, image_path: str | None = None) -> None:
        c = dict(crop)
        path = image_path or self._current_image_path()
        self.image_crop = c
        if path:
            self.image_crops[path] = c
            if path in self.image_overlays:
                self.image_overlays[path]["image_crop"] = c
            else:
                self.image_overlays[path] = self._make_default_overlay()
                self.image_overlays[path]["image_crop"] = c

    def _thumbnail_pixmap(self, image_path: str, thumb_size: int = 100) -> QPixmap | None:
        """Thumbnail using the per-image crop (matches preview and final video)."""
        pixmap = QPixmap(image_path)
        if pixmap.isNull():
            return None
        cr = self.get_image_crop(image_path)
        cw, ch = pixmap.width(), pixmap.height()
        sx = int(cr["left"] * cw)
        sy = int(cr["top"] * ch)
        sw = max(1, int((cr["right"] - cr["left"]) * cw))
        sh = max(1, int((cr["bottom"] - cr["top"]) * ch))
        cropped = pixmap.copy(sx, sy, sw, sh)
        return cropped.scaled(
            thumb_size,
            thumb_size,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )

    def _refresh_image_list_item(self, image_path: str) -> None:
        for i, path in enumerate(self.images):
            if path != image_path:
                continue
            item = self.images_list.item(i)
            if not item:
                return
            filename = os.path.basename(image_path)
            if any(t.strip() for t in _normalize_texts_boxes(self.image_overlays.get(image_path, {}))[0]):
                item.setText(f"{filename}  ✓")
                item.setToolTip(f"{image_path}\n(Text saved for this image)")
            else:
                item.setText(filename)
                item.setToolTip(image_path)
            return

    def _refresh_image_list_thumbnail(self, image_path: str) -> None:
        for i, path in enumerate(self.images):
            if path != image_path:
                continue
            item = self.images_list.item(i)
            if not item:
                return
            scaled_pixmap = self._thumbnail_pixmap(image_path)
            if scaled_pixmap is not None:
                item.setIcon(QIcon(scaled_pixmap))
            return

    def update_images_list(self):
        """Update the images list display"""
        current_row = self.images_list.currentRow()
        self._block_list_signals = True
        self.images_list.blockSignals(True)
        try:
            self.images_list.clear()
            self.images_count_label.setText(f"Images ({len(self.images)})")

            for image_path in self.images:
                item = QListWidgetItem()

                scaled_pixmap = self._thumbnail_pixmap(image_path)
                if scaled_pixmap is not None:
                    item.setIcon(QIcon(scaled_pixmap))

                filename = os.path.basename(image_path)
                overlay = self.image_overlays.get(image_path, {})
                if any(t.strip() for t in _normalize_texts_boxes(overlay)[0]):
                    item.setText(f"{filename}  ✓")
                    item.setToolTip(f"{image_path}\n(Text saved for this image)")
                else:
                    item.setText(filename)
                    item.setToolTip(image_path)

                self.images_list.addItem(item)

            if 0 <= current_row < len(self.images):
                self.images_list.setCurrentRow(current_row)
                self.selected_image_index = current_row
            elif self.images:
                self.images_list.setCurrentRow(0)
                self.selected_image_index = 0
        finally:
            self.images_list.blockSignals(False)
            self._block_list_signals = False

        # Update button states after refreshing the list
        self.update_reorder_button_states()
            
    def on_text_changed(self):
        """Handle text changes"""
        if self._validating_text or self._loading_overlay:
            return
        path = self._image_path_at(self.selected_image_index)
        if path:
            self._stash_active_text_for(path)
            texts, _ = _normalize_texts_boxes(self.image_overlays[path])
            self.text = texts[0]
            self._refresh_image_list_item(path)
        self.adjust_text_area_height()
        self.validate_text_settings()
        self.data_changed.emit()

    def on_bold_changed(self, checked: bool) -> None:
        if self._loading_overlay:
            return
        self.font_bold = checked
        self._save_current_image_overlay()
        self.data_changed.emit()
        if hasattr(self.parent, 'update_preview'):
            self.parent.update_preview()

    def _update_color_swatch(self) -> None:
        if hasattr(self, "color_swatch"):
            self.color_swatch.setStyleSheet(
                f"background-color: {self.text_color}; border: 1px solid #888; border-radius: 3px;"
            )

    def on_align_changed(self, label: str) -> None:
        if self._loading_overlay:
            return
        self.text_align = label.lower()
        self._save_current_image_overlay()
        self.data_changed.emit()
        if hasattr(self.parent, 'update_preview'):
            self.parent.update_preview()

    def pick_text_color(self) -> None:
        if self._loading_overlay:
            return
        color = QColorDialog.getColor(QColor(self.text_color), self, "Choose text color")
        if not color.isValid():
            return
        self.text_color = color.name()
        self._update_color_swatch()
        self._save_current_image_overlay()
        self.data_changed.emit()
        if hasattr(self.parent, 'update_preview'):
            self.parent.update_preview()
    
    def adjust_text_area_height(self):
        """Adjust text area height based on content"""
        text = self.text_edit.toPlainText()
        if not text:
            # Set minimum height when empty
            self.text_edit.setMinimumHeight(60)
            return
            
        # Count lines and calculate required height
        lines = text.split('\n')
        num_lines = len(lines)
        
        # Calculate height based on line count and font size
        # Base height: padding (10px) + line height (approximately 16px per line)
        base_height = 10
        line_height = 16
        required_height = base_height + (num_lines * line_height)
        
        # Set minimum and preferred height
        min_height = max(60, required_height)
        self.text_edit.setMinimumHeight(min_height)
        
        # If text area is currently smaller than needed, expand it
        current_height = self.text_edit.height()
        if current_height < min_height:
            self.text_edit.setFixedHeight(min_height)
        
    def on_font_changed(self):
        """Handle font changes"""
        if self._loading_overlay:
            return
        self.font = self.font_combo.currentText()
        print(f"DEBUG: Font changed to: {self.font}")
        self._save_current_image_overlay()
        self.data_changed.emit()
        # Emit font changed signal to notify main window
        self.font_changed.emit(self.font)
        # Force immediate preview update
        if hasattr(self.parent, 'update_preview'):
            self.parent.update_preview()
        
    def on_font_size_changed(self):
        """Handle font size slider changes"""
        if self._loading_overlay:
            return
        print("DEBUG: on_font_size_changed method called!")
        self.font_size = self.font_size_slider.value()
        self.font_size_label.setText(f"{self.font_size}")
        print(f"DEBUG: Font size changed to {self.font_size}")
        print(f"DEBUG: Slider value: {self.font_size_slider.value()}")
        print(f"DEBUG: Label text: {self.font_size_label.text()}")
        
        # Validate text settings after font size change
        self.validate_text_settings()
        self._save_current_image_overlay()
        
        self.data_changed.emit()
        # Force immediate preview update
        if hasattr(self.parent, 'update_preview'):
            self.parent.update_preview()
        
    def on_line_spacing_changed(self):
        """Handle line spacing slider changes"""
        if self._loading_overlay:
            return
        print("DEBUG: on_line_spacing_changed method called!")
        self.line_spacing = self.line_spacing_slider.value() / 10.0  # Convert back to float (12 -> 1.2)
        self.line_spacing_label.setText(f"{self.line_spacing:.1f}")
        print(f"DEBUG: Line spacing changed to {self.line_spacing}")
        print(f"DEBUG: Slider value: {self.line_spacing_slider.value()}")
        print(f"DEBUG: Label text: {self.line_spacing_label.text()}")
        
        # Validate text settings after line spacing change
        self.validate_text_settings()
        self._save_current_image_overlay()
        
        self.data_changed.emit()
        
    def _visible_preview_row(self) -> int:
        """Image row currently most visible in the list viewport."""
        if self.images_list.count() == 0:
            return -1
        vp = self.images_list.viewport()
        for point in (
            QPoint(vp.width() // 2, vp.height() // 2),
            QPoint(8, 8),
            QPoint(8, max(8, vp.height() - 8)),
        ):
            item = self.images_list.itemAt(point)
            if item is not None:
                return self.images_list.row(item)
        return self.images_list.currentRow()

    def _on_images_list_scrolled(self, _value: int) -> None:
        """Update preview to the image visible while scrolling the list."""
        if self._block_list_signals:
            return
        row = self._visible_preview_row()
        if row < 0 or row == self.selected_image_index:
            return
        self.images_list.blockSignals(True)
        try:
            self.images_list.setCurrentRow(row)
        finally:
            self.images_list.blockSignals(False)
        self.on_image_selected(row)

    def on_image_selected(self, row):
        """Handle when an image is selected in the list"""
        if self._block_list_signals:
            return
        if row < 0 or row >= len(self.images):
            return

        old_row = self.selected_image_index
        if 0 <= old_row < len(self.images) and old_row != row:
            old_path = self._image_path_at(old_row)
            self._save_image_overlay_for(old_path)
            if hasattr(self.parent, 'status_bar'):
                self.parent.status_bar.showMessage(
                    f"Saved text for {os.path.basename(old_path)}", 2000
                )

        self.selected_image_index = row
        selected_image_path = self.images[row]
        self._apply_image_overlay(selected_image_path)
        print(f"DEBUG: Image selected: {selected_image_path} (index: {row})")
        self.image_selected.emit(selected_image_path)
        self.data_changed.emit()

        # Update button states
        self.update_reorder_button_states()
            
    def on_images_reordered(self, top_left, bottom_right, roles):
        """Handle when images are reordered via drag and drop"""
        # Update the images list to match the new order in the list widget
        new_images = []
        for i in range(self.images_list.count()):
            item = self.images_list.item(i)
            if item:
                # Extract the file path from the item text (remove the filename prefix)
                item_text = item.text()
                # Find the original image path that matches this filename
                for img_path in self.images:
                    if os.path.basename(img_path) in item_text:
                        new_images.append(img_path)
                        break
        
        # Update the images list with the new order
        if new_images and len(new_images) == len(self.images):
            self.images = new_images
            print(f"DEBUG: Images reordered. New order: {[os.path.basename(img) for img in self.images]}")
            
            # Update the selected image index if needed
            if self.selected_image_index >= len(self.images):
                self.selected_image_index = len(self.images) - 1
            
            self.data_changed.emit()
            
            # Show a brief status message
            if hasattr(self.parent, 'status_bar'):
                self.parent.status_bar.showMessage(f"Images reordered successfully!", 2000)
    
    def move_image_up(self):
        """Move the selected image up in the list"""
        current_row = self.images_list.currentRow()
        if current_row > 0 and current_row < len(self.images):
            # Swap images in the list
            self.images[current_row], self.images[current_row - 1] = self.images[current_row - 1], self.images[current_row]
            
            # Update the list widget
            self.update_images_list()
            
            # Set the selection to the moved item
            self.images_list.setCurrentRow(current_row - 1)
            
            # Update button states
            self.update_reorder_button_states()
            
            # Emit data changed signal
            self.data_changed.emit()
            
            # Show status message
            if hasattr(self.parent, 'status_bar'):
                self.parent.status_bar.showMessage(f"Moved image up", 1500)
    
    def move_image_down(self):
        """Move the selected image down in the list"""
        current_row = self.images_list.currentRow()
        if current_row >= 0 and current_row < len(self.images) - 1:
            # Swap images in the list
            self.images[current_row], self.images[current_row + 1] = self.images[current_row + 1], self.images[current_row]
            
            # Update the list widget
            self.update_images_list()
            
            # Set the selection to the moved item
            self.images_list.setCurrentRow(current_row + 1)
            
            # Update button states
            self.update_reorder_button_states()
            
            # Emit data changed signal
            self.data_changed.emit()
            
            # Show status message
            if hasattr(self.parent, 'status_bar'):
                self.parent.status_bar.showMessage(f"Moved image down", 1500)
    
    def update_reorder_button_states(self):
        """Update the enabled/disabled state of reorder buttons"""
        current_row = self.images_list.currentRow()
        total_items = len(self.images)
        
        # Enable/disable up button
        self.move_up_btn.setEnabled(current_row > 0 and total_items > 1)
        
        # Enable/disable down button
        self.move_down_btn.setEnabled(current_row >= 0 and current_row < total_items - 1 and total_items > 1)
    
    def initialize_spell_checker(self):
        """Initialize spell checker if available"""
        try:
            import enchant
            self.spell_checker = enchant.Dict("en_US")
            print("DEBUG: Spell checker initialized successfully")
            print(f"DEBUG: Spell checker object: {self.spell_checker}")
        except ImportError:
            print("DEBUG: PyEnchant not available, spell checking disabled")
            self.spell_checker = None
        except Exception as e:
            print(f"DEBUG: Error initializing spell checker: {e}")
            self.spell_checker = None
    
    def check_spelling(self, text):
        """Check spelling in text and return list of misspelled words"""
        if not self.spell_checker or not text:
            return []
        
        words = text.split()
        misspelled = []
        
        for word in words:
            # Clean word (remove punctuation)
            clean_word = ''.join(c for c in word if c.isalnum())
            if clean_word and len(clean_word) > 1:  # Skip single characters
                if not self.spell_checker.check(clean_word):
                    misspelled.append(clean_word)
                    print(f"DEBUG: Found misspelled word: '{clean_word}' (original: '{word}')")
        
        if misspelled:
            print(f"DEBUG: Total misspelled words: {misspelled}")
        
        return misspelled
    
    def highlight_spelling_errors(self, text):
        """Highlight spelling errors in the text edit widget"""
        if not self.spell_checker or not text.strip():
            return

        self.text_edit.blockSignals(True)
        try:
            self._highlight_spelling_errors_inner(text)
        finally:
            self.text_edit.blockSignals(False)

    def _highlight_spelling_errors_inner(self, text):
        cursor = self.text_edit.textCursor()
        cursor.select(cursor.SelectionType.Document)
        cursor.setCharFormat(QTextCharFormat())
        
        # Check for spelling errors
        self.spelling_errors = self.check_spelling(text)
        
        if not self.spelling_errors:
            print("DEBUG: No spelling errors found")
            return
        
        print(f"DEBUG: Highlighting {len(self.spelling_errors)} misspelled words")
        
        # Highlight misspelled words
        error_format = QTextCharFormat()
        error_format.setUnderlineColor(QColor(255, 0, 0))  # Red underline
        error_format.setUnderlineStyle(error_format.UnderlineStyle.SingleUnderline)
        
        # Process each word in the original text
        words = text.split()
        current_pos = 0
        
        for word in words:
            # Clean the word for spell checking
            clean_word = ''.join(c for c in word if c.isalnum())
            
            # Check if this clean word is misspelled
            if clean_word in self.spelling_errors:
                # Find the position of this word in the text
                word_start = text.find(word, current_pos)
                if word_start != -1:
                    # Create cursor to highlight this specific word
                    cursor = self.text_edit.textCursor()
                    cursor.setPosition(word_start)
                    cursor.setPosition(word_start + len(word), cursor.MoveMode.KeepAnchor)
                    cursor.mergeCharFormat(error_format)
            
            # Update position for next search
            current_pos = text.find(word, current_pos) + len(word)
    
    def check_text_overflow(self, text, font_size, line_spacing):
        """Check if text will overflow the video frame"""
        if not text.strip():
            return False, "No text to check"
        
        try:
            # Import video format manager to get current format
            from video_formats import VideoFormatManager
            format_manager = VideoFormatManager()
            current_format = format_manager.current_format
            
            # Get text area dimensions from current format
            if hasattr(current_format, 'calculate_text_area'):
                # For TikTok Portrait format
                if current_format.name == "TikTok Portrait (9:16)":
                    text_area_height = 960  # Bottom half of 1920px height
                    max_line_width = 1000  # 1080px - 80px margins
                # For Instagram Square format
                elif current_format.name == "Instagram Square (1:1)":
                    text_area_height = 200  # Fixed text overlay height
                    max_line_width = 1020  # 1080px - 60px margins
                # For YouTube Landscape format
                elif current_format.name == "YouTube Landscape (16:9)":
                    text_area_height = 150  # Fixed text overlay height
                    max_line_width = 1820  # 1920px - 100px margins
                else:
                    # Default fallback
                    text_area_height = 400
                    max_line_width = 1000
            else:
                # Fallback dimensions
                text_area_height = 400
                max_line_width = 1000
            
            # Create temporary font for measurement
            temp_font = QFont(self.font, font_size)
            font_metrics = QFontMetrics(temp_font)
            
            # Calculate line height
            line_height = int(font_metrics.height() * line_spacing)
            
            # Split text into lines and calculate total height
            lines = text.split('\n')
            total_height = 0
            
            for line in lines:
                if line.strip():
                    # Word wrap the line
                    words = line.split()
                    current_line = ""
                    line_count = 0
                    
                    for word in words:
                        test_line = current_line + " " + word if current_line else word
                        text_width = font_metrics.horizontalAdvance(test_line)
                        
                        if text_width <= max_line_width:
                            current_line = test_line
                        else:
                            if current_line:
                                line_count += 1
                                current_line = word
                            else:
                                # Word is too long, force it on a line
                                line_count += 1
                                current_line = word
                    
                    if current_line:
                        line_count += 1
                    
                    total_height += line_count * line_height
                else:
                    # Empty line
                    total_height += line_height
            
            # Check if text overflows
            if total_height > text_area_height:
                overflow_amount = total_height - text_area_height
                return True, f"Text is {overflow_amount}px too tall. Try reducing font size or line spacing."
            else:
                return False, "Text fits within video frame"
                
        except Exception as e:
            print(f"DEBUG: Error checking text overflow: {e}")
            return False, "Could not check text overflow"
    
    def collect_validation_issues(self) -> list[dict]:
        """Find spelling issues across every image in this group."""
        self._save_current_image_overlay()
        issues = []
        for image_index, image_path in enumerate(self.images):
            overlay = self.image_overlays.get(image_path, {})
            texts, _ = _normalize_texts_boxes(overlay)
            for text_index, text in enumerate(texts):
                if not text.strip():
                    continue
                words = self.check_spelling(text)
                if words:
                    issues.append({
                        "image_index": image_index,
                        "image_path": image_path,
                        "text_index": text_index,
                        "type": "spelling",
                        "words": words,
                    })
        return issues

    def focus_validation_issue(self, image_index: int, text_index: int = 0) -> None:
        """Select the image/text box with a validation issue and highlight errors."""
        if image_index < 0 or image_index >= len(self.images):
            return
        self.images_list.blockSignals(True)
        try:
            self.images_list.setCurrentRow(image_index)
            item = self.images_list.item(image_index)
            if item is not None:
                self.images_list.scrollToItem(item)
        finally:
            self.images_list.blockSignals(False)
        self.on_image_selected(image_index)
        self.set_active_text_box(text_index)
        self.highlight_spelling_errors(self.text_edit.toPlainText())
        self.text_edit.setFocus()

    def validate_text_settings(self):
        """Validate current text settings and show warnings"""
        if self._validating_text:
            return True
        self._validating_text = True
        try:
            text = self.text_edit.toPlainText()
            self.highlight_spelling_errors(text)
            self.text_overflow_warning = False
            if self.spelling_errors and hasattr(self.parent, 'status_bar'):
                self.parent.status_bar.showMessage(
                    f"Spelling: {', '.join(self.spelling_errors[:5])}", 3000
                )
            return len(self.spelling_errors) == 0
        finally:
            self._validating_text = False
            
    def update_group_header(self):
        """Update the group header text with the current group number"""
        if hasattr(self, 'header'):
            self.header.setText(f"Image group #{self.group_number}")
        
    def paste_text(self):
        """Paste text from clipboard into the text area"""
        from PyQt6.QtWidgets import QApplication
        clipboard = QApplication.clipboard()
        text = clipboard.text()
        
        if text:
            # Insert text at current cursor position or replace current text
            if self.text_edit.toPlainText().strip():
                # If there's existing text, append to it
                current_text = self.text_edit.toPlainText()
                self.text_edit.setPlainText(current_text + "\n" + text)
            else:
                # If text area is empty, just paste the text
                self.text_edit.setPlainText(text)
            
            # Trigger text changed event
            self.on_text_changed()



    def get_group_data(self):
        """Get the current group data"""
        self._save_current_image_overlay()
        return {
            'widget': self,
            'images': self.images.copy(),
            'text': self.text,
            'font': self.font,
            'font_size': self.font_size,
            'line_spacing': self.line_spacing,
            'font_bold': self.font_bold,
            'image_crop': dict(self.image_crop),
            'image_crops': {k: dict(v) for k, v in self.image_crops.items()},
            'image_overlays': {k: dict(v) for k, v in self.image_overlays.items()},
            'text_box': dict(self.text_boxes[0]),
            'text_boxes': [dict(b) for b in self.text_boxes],
            'texts': list(_normalize_texts_boxes(self.get_image_overlay())[0]),
            'text_align': self.text_align,
            'text_color': self.text_color,
        }

    def update_slide_layout(self, image_crop: dict, text_boxes: list) -> None:
        self.set_image_crop(image_crop)
        self.text_boxes = [dict(b) for b in text_boxes]
        self.text_box = self.text_boxes[0]
        self._save_current_image_overlay()
        path = self._current_image_path()
        if path:
            self._refresh_image_list_thumbnail(path)
        self.data_changed.emit()
        
    def set_group_data(self, data):
        """Set the group data"""
        if data:
            self.images = data.get('images', [])
            self.text = data.get('text', '')
            self.font = data.get('font', 'Arial')
            self.font_size = data.get('font_size', 80)
            self.line_spacing = data.get('line_spacing', 1.2)
            self.font_bold = data.get('font_bold', True)
            legacy_crop = data.get('image_crop', dict(self._default_crop))
            legacy_text_box = data.get('text_box', _default_text_box())
            self.image_crops = {k: dict(v) for k, v in data.get('image_crops', {}).items()}
            loaded_overlays = {k: dict(v) for k, v in data.get('image_overlays', {}).items()}
            self.image_overlays = {}
            for i, img in enumerate(self.images):
                if img in loaded_overlays:
                    self.image_overlays[img] = loaded_overlays[img]
                else:
                    self.image_overlays[img] = self._make_default_overlay()
                    self.image_overlays[img]["image_crop"] = dict(
                        self.image_crops.get(img, legacy_crop)
                    )
                    boxes = _default_text_boxes()
                    self.image_overlays[img]["text_boxes"] = [dict(legacy_text_box), dict(boxes[1])]
                    self.image_overlays[img]["text_box"] = dict(legacy_text_box)
                    self.image_overlays[img]["text_box2"] = dict(boxes[1])
                    texts = ["", ""]
                    if i == 0 and self.text:
                        texts[0] = self.text
                    self.image_overlays[img]["texts"] = texts
                    self.image_overlays[img]["text"] = texts[0]
                    self.image_overlays[img]["text2"] = texts[1]
                self.image_crops[img] = dict(
                    self.image_overlays[img].get("image_crop", legacy_crop)
                )
            if self.images:
                idx = min(self.selected_image_index, len(self.images) - 1)
                self.selected_image_index = idx
                self.update_images_list()
                self._apply_image_overlay(self.images[idx])
    
    def get_preview_pixmap(self):
        """Get a preview pixmap for this group"""
        from PyQt6.QtGui import QPainter, QFont, QColor
        import os
        
        # Create a 400x711 pixmap (9:16 aspect ratio to match video output)
        pixmap = QPixmap(400, 711)
        pixmap.fill(QColor(255, 255, 255))  # White background
        
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        # Image area - should take up more space than text in 9:16 ratio
        # For 400x711 preview: image should be ~400px tall, text ~311px tall
        image_area = pixmap.rect()
        image_area.setHeight(400)  # Image takes up 400px (56% of total height)
        painter.fillRect(image_area, QColor(240, 240, 240))
        
        # Try to load and display actual images
        if self.images:
            try:
                # Load the selected image (or first image if none selected)
                selected_index = min(self.selected_image_index, len(self.images) - 1)
                selected_image_path = self.images[selected_index]
                if os.path.exists(selected_image_path):
                    # Load the image with error handling for PNG warnings
                    try:
                        image_pixmap = QPixmap(selected_image_path)
                        if not image_pixmap.isNull():
                            # Scale the image to fill the full width of the preview area (400px)
                            # Scale to full width, let height be determined by aspect ratio
                            scaled_pixmap = image_pixmap.scaled(400, 400, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
                            
                            # Position the image at the top of the image area (no centering)
                            x = 0  # Start at left edge for full width
                            y = 0  # Start at top of image area
                            painter.drawPixmap(x, y, scaled_pixmap)
                            
                            # Draw image count overlay
                            painter.setPen(QColor(255, 255, 255))
                            painter.setFont(QFont("Arial", 10, QFont.Weight.Bold))
                            painter.drawText(10, 10, 100, 30, Qt.AlignmentFlag.AlignLeft, f"{len(self.images)} images")
                        else:
                            # Fallback if image loading fails
                            painter.setPen(QColor(100, 100, 100))
                            painter.setFont(QFont("Arial", 12))
                            painter.drawText(image_area, Qt.AlignmentFlag.AlignCenter, f"Image Group #{self.group_number}\n{len(self.images)} images")
                    except Exception as img_error:
                        print(f"DEBUG: Error loading image {selected_image_path}: {img_error}")
                        # Fallback if image loading fails
                        painter.setPen(QColor(100, 100, 100))
                        painter.setFont(QFont("Arial", 12))
                        painter.drawText(image_area, Qt.AlignmentFlag.AlignCenter, f"Image Group #{self.group_number}\n{len(self.images)} images")
                else:
                    # Fallback if image file doesn't exist
                    painter.setPen(QColor(100, 100, 100))
                    painter.setFont(QFont("Arial", 12))
                    painter.drawText(image_area, Qt.AlignmentFlag.AlignCenter, f"Image Group #{self.group_number}\n{len(self.images)} images")
            except Exception as e:
                print(f"DEBUG: Error loading image for preview: {e}")
                # Fallback
                painter.setPen(QColor(100, 100, 100))
                painter.setFont(QFont("Arial", 12))
                painter.drawText(image_area, Qt.AlignmentFlag.AlignCenter, f"Image Group #{self.group_number}\n{len(self.images)} images")
        else:
            painter.setPen(QColor(150, 150, 150))
            painter.setFont(QFont("Arial", 12))
            painter.drawText(image_area, Qt.AlignmentFlag.AlignCenter, "Drop images here")
        
        # Text area - starts immediately below image area (no gap)
        text_area = pixmap.rect()
        text_area.setTop(400)  # Start immediately below image area
        painter.fillRect(text_area, QColor(255, 255, 255))
        
        # Draw text preview with better positioning
        if self.text:
            painter.setPen(QColor(0, 0, 0))
            # Use actual font size from slider, but scale it appropriately for preview
            preview_font_size = min(self.font_size, 40)  # Cap at 40px for preview readability
            font = QFont(self.font, preview_font_size)
            painter.setFont(font)
            
            # Get font metrics for accurate text measurement
            font_metrics = painter.fontMetrics()
            
            # Split text by explicit newlines first
            explicit_lines = self.text.split('\n')
            y = 410  # Start text immediately below image area (no gap)
            line_height = int(preview_font_size * self.line_spacing)
            
            # Process each explicit line with word wrapping
            for explicit_line in explicit_lines[:8]:  # Show first 8 lines max
                if explicit_line.strip():
                    # Word wrap this explicit line
                    words = explicit_line.split()
                    current_line = ""
                    
                    for word in words:
                        test_line = current_line + " " + word if current_line else word
                        # Check if line fits using actual font metrics
                        text_width = font_metrics.horizontalAdvance(test_line)
                        
                        if text_width <= 380:  # Available width minus margins
                            current_line = test_line
                        else:
                            # Draw current line if it exists
                            if current_line:
                                # Ensure text doesn't go below the preview area
                                if y + line_height > 690:  # Updated limit for 711px tall preview
                                    break
                                painter.drawText(10, y, 380, line_height, Qt.AlignmentFlag.AlignCenter, current_line)
                                y += line_height
                            current_line = word
                    
                    # Draw the last line of this explicit line
                    if current_line and y + line_height <= 690:  # Updated limit for 711px tall preview
                        painter.drawText(10, y, 380, line_height, Qt.AlignmentFlag.AlignCenter, current_line)
                        y += line_height
                else:
                    # Empty explicit line - add spacing
                    y += line_height
        else:
            painter.setPen(QColor(150, 150, 150))
            painter.setFont(QFont("Arial", 12))
            painter.drawText(text_area, Qt.AlignmentFlag.AlignCenter, "Add text here")
        
        painter.end()
        return pixmap
            


            
    def mousePressEvent(self, event):
        """Handle mouse press events"""
        super().mousePressEvent(event)
