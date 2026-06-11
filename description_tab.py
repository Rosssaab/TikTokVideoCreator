"""
Description Tab — generate TikTok titles and descriptions from slide caption text.
"""

from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import (
    QComboBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QSizePolicy,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from tiktok_description import (
    PRODUCT_URL,
    analyze_video,
    collect_slide_captions,
    format_slide_preview,
    generate_post_content,
    load_focus_tags,
    parse_focus_tags,
    save_focus_tags,
)


class DescriptionTab(QWidget):
    """Generate TikTok/YouTube post copy from image caption text."""

    def __init__(self, main_window=None):
        super().__init__(main_window)
        self._main_window = main_window
        self.current_title = ""
        self.current_description = ""
        self.current_hashtags = ""
        self._title_field: QLineEdit | None = None
        self._description_field: QTextEdit | None = None
        self._hashtags_field: QTextEdit | None = None
        self.setup_ui()
        saved_tags = load_focus_tags()
        self.focus_tags_edit.setText(saved_tags or "#pocketlawyer #parkingfine #pcn #legaladvice")
        self.refresh_slide_preview()

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self.refresh_and_generate()

    def setup_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(8)

        title = QLabel("TikTok Description Generator")
        title.setStyleSheet("font-size: 18px; font-weight: bold;")
        layout.addWidget(title)

        intro = QLabel(
            "Promotes PocketLawyer.life · detects your video topic from slide captions · "
            "writes hook, description and hashtags."
        )
        intro.setWordWrap(True)
        intro.setStyleSheet("color: #555; font-size: 12px;")
        layout.addWidget(intro)

        columns = QHBoxLayout()
        columns.setSpacing(12)

        # --- Left column: source / controls ---
        left_panel = QFrame()
        left_panel.setFrameShape(QFrame.Shape.StyledPanel)
        left_panel.setStyleSheet(
            "QFrame { background: #fafafa; border: 1px solid #ddd; border-radius: 6px; }"
        )
        left_col = QVBoxLayout(left_panel)
        left_col.setContentsMargins(10, 10, 10, 10)
        left_col.setSpacing(6)

        source_heading = QLabel("SOURCE")
        source_heading.setStyleSheet("font-weight: bold; font-size: 13px; color: #444;")
        left_col.addWidget(source_heading)

        focus_label = QLabel("Focus hashtags / topics")
        focus_label.setStyleSheet("font-weight: bold; font-size: 12px;")
        left_col.addWidget(focus_label)

        self.focus_tags_edit = QLineEdit()
        self.focus_tags_edit.setPlaceholderText("#pocketlawyer #parkingfine #pcn")
        self.focus_tags_edit.setToolTip(
            "Hashtags or keywords for this video's subject. PocketLawyer.life is always included."
        )
        left_col.addWidget(self.focus_tags_edit)

        self.detected_subject_label = QLabel("")
        self.detected_subject_label.setStyleSheet(
            "color: #1565C0; font-size: 11px; font-weight: bold;"
        )
        self.detected_subject_label.setWordWrap(True)
        left_col.addWidget(self.detected_subject_label)

        preview_header = QHBoxLayout()
        preview_label = QLabel("Slide captions")
        preview_label.setStyleSheet("font-weight: bold; font-size: 12px;")
        preview_header.addWidget(preview_label)
        preview_header.addStretch()
        self.refresh_btn = QPushButton("Refresh")
        self.refresh_btn.clicked.connect(self.refresh_slide_preview)
        preview_header.addWidget(self.refresh_btn)
        left_col.addLayout(preview_header)

        self.slide_preview = QTextEdit()
        self.slide_preview.setReadOnly(True)
        self.slide_preview.setMinimumHeight(120)
        self.slide_preview.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding
        )
        self.slide_preview.setPlaceholderText("Caption text from Video Editor appears here.")
        self.slide_preview.setStyleSheet(
            "QTextEdit { border: 1px solid #ccc; border-radius: 4px; background: white; font-size: 11px; }"
        )
        left_col.addWidget(self.slide_preview, 1)

        platform_layout = QHBoxLayout()
        platform_layout.addWidget(QLabel("Platform:"))
        self.platform_combo = QComboBox()
        self.platform_combo.addItems(["TikTok", "YouTube"])
        self.platform_combo.currentTextChanged.connect(self._on_platform_changed)
        platform_layout.addWidget(self.platform_combo, 1)
        left_col.addLayout(platform_layout)

        self.generate_btn = QPushButton("Generate Description")
        self.generate_btn.setStyleSheet(
            """
            QPushButton {
                background-color: #2196F3;
                color: white;
                border: none;
                padding: 10px 16px;
                border-radius: 5px;
                font-weight: bold;
                font-size: 13px;
            }
            QPushButton:hover { background-color: #1976D2; }
            """
        )
        self.generate_btn.clicked.connect(self.generate_description)
        left_col.addWidget(self.generate_btn)

        # --- Right column: generated output ---
        right_panel = QFrame()
        right_panel.setFrameShape(QFrame.Shape.StyledPanel)
        right_panel.setStyleSheet(
            "QFrame { background: white; border: 1px solid #ddd; border-radius: 6px; }"
        )
        right_col = QVBoxLayout(right_panel)
        right_col.setContentsMargins(10, 10, 10, 10)
        right_col.setSpacing(6)

        output_heading = QLabel("GENERATED CONTENT")
        output_heading.setStyleSheet("font-weight: bold; font-size: 13px; color: #444;")
        right_col.addWidget(output_heading)

        self.results_widget = QWidget()
        self.results_layout = QVBoxLayout(self.results_widget)
        self.results_layout.setContentsMargins(0, 0, 0, 0)
        self.results_layout.setSpacing(6)
        right_col.addWidget(self.results_widget, 1)

        copy_grid = QGridLayout()
        copy_grid.setHorizontalSpacing(6)
        copy_grid.setVerticalSpacing(6)
        self.copy_title_btn = QPushButton("Copy Title")
        self.copy_title_btn.clicked.connect(self.copy_title)
        copy_grid.addWidget(self.copy_title_btn, 0, 0)

        self.copy_description_btn = QPushButton("Copy Description")
        self.copy_description_btn.clicked.connect(self.copy_description)
        copy_grid.addWidget(self.copy_description_btn, 0, 1)

        self.copy_all_btn = QPushButton("Copy All")
        self.copy_all_btn.clicked.connect(self.copy_all)
        copy_grid.addWidget(self.copy_all_btn, 1, 0)

        self.copy_hashtags_btn = QPushButton("Copy Hashtags")
        self.copy_hashtags_btn.clicked.connect(self.copy_hashtags)
        copy_grid.addWidget(self.copy_hashtags_btn, 1, 1)
        right_col.addLayout(copy_grid)

        columns.addWidget(left_panel, 2)
        columns.addWidget(right_panel, 3)
        layout.addLayout(columns, 1)

        self._style_copy_buttons()
        self.show_no_content_message()

    def _style_copy_buttons(self) -> None:
        self.copy_title_btn.setStyleSheet(
            "QPushButton { background-color: #4CAF50; color: white; border: none; "
            "padding: 8px 16px; border-radius: 4px; font-weight: bold; }"
            "QPushButton:hover { background-color: #45a049; }"
        )
        self.copy_description_btn.setStyleSheet(
            "QPushButton { background-color: #FF9800; color: white; border: none; "
            "padding: 8px 16px; border-radius: 4px; font-weight: bold; }"
            "QPushButton:hover { background-color: #F57C00; }"
        )
        self.copy_all_btn.setStyleSheet(
            "QPushButton { background-color: #607D8B; color: white; border: none; "
            "padding: 8px 16px; border-radius: 4px; font-weight: bold; }"
            "QPushButton:hover { background-color: #455A64; }"
        )
        self.copy_hashtags_btn.setStyleSheet(
            "QPushButton { background-color: #7B1FA2; color: white; border: none; "
            "padding: 8px 16px; border-radius: 4px; font-weight: bold; }"
            "QPushButton:hover { background-color: #6A1B9A; }"
        )

    @staticmethod
    def _split_body_and_hashtags(description: str) -> tuple[str, str]:
        """Separate marketing copy from the hashtag line(s) at the end."""
        lines = description.strip().splitlines()
        tag_lines: list[str] = []
        body_lines: list[str] = lines
        while body_lines and any("#" in line for line in body_lines[-1:]):
            last = body_lines.pop().strip()
            if last:
                tag_lines.insert(0, last)
        body = "\n".join(body_lines).strip()
        tags = " ".join(tag_lines).strip()
        if not tags:
            for line in reversed(lines):
                if "#" in line:
                    tags = line.strip()
                    body = description.replace(line, "").strip()
                    break
        return body, tags

    def _video_editor_tab(self):
        if self._main_window and hasattr(self._main_window, "video_editor_tab"):
            return self._main_window.video_editor_tab
        return None

    def _status(self, message: str, *, ms: int = 4000) -> None:
        if self._main_window and hasattr(self._main_window, "status_bar"):
            self._main_window.status_bar.showMessage(message, ms)

    def get_slide_captions(self) -> list[dict]:
        return collect_slide_captions(self._video_editor_tab())

    def refresh_slide_preview(self) -> None:
        slides = self.get_slide_captions()
        if slides:
            self.slide_preview.setPlainText(format_slide_preview(slides))
        else:
            self.slide_preview.setPlainText("")
            self.detected_subject_label.setText("")

    def refresh_and_generate(self) -> None:
        """Reload slide captions from Video Editor and generate TikTok copy."""
        self.refresh_slide_preview()
        self.generate_description()

    def _on_platform_changed(self, _platform: str) -> None:
        if self.current_title and self.current_description:
            self.generate_description()

    def generate_description(self) -> None:
        save_focus_tags(self.focus_tags_edit.text())
        slides = self.get_slide_captions()
        focus_tags = parse_focus_tags(self.focus_tags_edit.text())
        platform = self.platform_combo.currentText()

        if not slides:
            self.show_no_content_message()
            self.current_title = ""
            self.current_description = ""
            self.detected_subject_label.setText(
                "No slide captions found — add text in Video Editor first."
            )
            self._status("Description: no slide captions found in Video Editor.")
            return

        brief = analyze_video(slides, focus_tags)
        self.detected_subject_label.setText(
            f"Detected topic: {brief.subject_label.title()} · Promoting {PRODUCT_URL}"
        )

        title, description = generate_post_content(slides, focus_tags, platform=platform)
        self.display_results(title, description)
        self.current_title = title
        self.current_description = description
        self._status(
            f"Description generated for {brief.subject_label} ({platform}). "
            "Edit below, then Copy Description."
        )

    def display_results(self, title: str, description: str) -> None:
        body, hashtags = self._split_body_and_hashtags(description)
        self.current_hashtags = hashtags

        for i in reversed(range(self.results_layout.count())):
            widget = self.results_layout.itemAt(i).widget()
            if widget is not None:
                widget.setParent(None)

        title_frame = QFrame()
        title_frame.setStyleSheet(
            "QFrame { border: 2px solid #2196F3; border-radius: 6px; "
            "background-color: #E3F2FD; padding: 8px; }"
        )
        title_layout = QVBoxLayout(title_frame)
        title_layout.setSpacing(4)
        title_header = QLabel("TITLE")
        title_header.setStyleSheet("font-weight: bold; color: #1976D2; font-size: 12px;")
        title_layout.addWidget(title_header)

        self._title_field = QLineEdit()
        self._title_field.setText(title)
        self._title_field.setMinimumHeight(36)
        self._title_field.textChanged.connect(self._sync_title_from_field)
        title_layout.addWidget(self._title_field)
        self.results_layout.addWidget(title_frame)

        desc_frame = QFrame()
        desc_frame.setStyleSheet(
            "QFrame { border: 2px solid #FF9800; border-radius: 6px; "
            "background-color: #FFF3E0; padding: 8px; }"
        )
        desc_layout = QVBoxLayout(desc_frame)
        desc_layout.setSpacing(4)
        desc_header = QLabel("DESCRIPTION")
        desc_header.setStyleSheet("font-weight: bold; color: #F57C00; font-size: 12px;")
        desc_layout.addWidget(desc_header)

        self._description_field = QTextEdit()
        self._description_field.setPlainText(body)
        self._description_field.setMinimumHeight(160)
        self._description_field.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding
        )
        self._description_field.setVerticalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAsNeeded
        )
        font = QFont()
        font.setPointSize(11)
        self._description_field.setFont(font)
        self._description_field.textChanged.connect(self._sync_description_from_field)
        desc_layout.addWidget(self._description_field, 1)
        self.results_layout.addWidget(desc_frame, 1)

        tags_frame = QFrame()
        tags_frame.setStyleSheet(
            "QFrame { border: 2px solid #7B1FA2; border-radius: 6px; "
            "background-color: #F3E5F5; padding: 8px; }"
        )
        tags_layout = QVBoxLayout(tags_frame)
        tags_layout.setSpacing(4)
        tags_header = QLabel("HASHTAGS")
        tags_header.setStyleSheet("font-weight: bold; color: #6A1B9A; font-size: 12px;")
        tags_layout.addWidget(tags_header)

        self._hashtags_field = QTextEdit()
        self._hashtags_field.setPlainText(hashtags or "(none generated)")
        self._hashtags_field.setMinimumHeight(64)
        self._hashtags_field.setMaximumHeight(90)
        self._hashtags_field.setVerticalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAsNeeded
        )
        self._hashtags_field.textChanged.connect(self._sync_description_from_field)
        tags_layout.addWidget(self._hashtags_field)
        self.results_layout.addWidget(tags_frame)
        self._sync_description_from_field()

    def _sync_title_from_field(self) -> None:
        if self._title_field is not None:
            self.current_title = self._title_field.text().strip()

    def _sync_description_from_field(self) -> None:
        body = ""
        tags = ""
        if self._description_field is not None:
            body = self._description_field.toPlainText().strip()
        if self._hashtags_field is not None:
            tags = self._hashtags_field.toPlainText().strip()
            if tags == "(none generated)":
                tags = ""
        self.current_hashtags = tags
        if body and tags:
            self.current_description = f"{body}\n\n{tags}"
        else:
            self.current_description = body or tags

    def show_no_content_message(self) -> None:
        for i in reversed(range(self.results_layout.count())):
            widget = self.results_layout.itemAt(i).widget()
            if widget is not None:
                widget.setParent(None)

        label = QLabel(
            "No caption text found on your images.\n\n"
            "Add text to your slides in the Video Editor tab, then click Refresh "
            "or Generate Description."
        )
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        label.setStyleSheet("color: #666; font-size: 14px; padding: 30px;")
        label.setWordWrap(True)
        self.results_layout.addWidget(label)

    def _copy_text(self, text: str, message: str) -> None:
        if not text:
            return
        from PyQt6.QtWidgets import QApplication

        QApplication.clipboard().setText(text)
        self._status(message, ms=2000)

    def copy_title(self) -> None:
        self._copy_text(self.current_title, "Title copied to clipboard.")

    def copy_description(self) -> None:
        self._copy_text(self.current_description, "Description copied to clipboard.")

    def copy_hashtags(self) -> None:
        self._copy_text(self.current_hashtags, "Hashtags copied to clipboard.")

    def copy_all(self) -> None:
        if not self.current_title and not self.current_description:
            return
        combined = self.current_title
        if self.current_description:
            if combined:
                combined += "\n\n"
            combined += self.current_description
        self._copy_text(combined, "Title and description copied to clipboard.")
