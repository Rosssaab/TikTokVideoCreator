"""
Interactive slide preview — full-frame image with draggable text overlays and crop handles.
"""

from __future__ import annotations

import os

from PyQt6.QtCore import Qt, QRect, QPoint, pyqtSignal, QUrl, QTimer
from PyQt6.QtGui import QPixmap, QPainter, QFont, QColor, QPen, QBrush, QCursor, QImageReader
from PyQt6.QtMultimedia import QMediaPlayer

from audio_input_devices import create_playback_audio_output
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel, QScrollArea, QSizePolicy, QSpinBox,
)

from slide_text_layout import (
    NUM_TEXT_BOXES,
    PREVIEW_REF_W,
    default_text_box,
    default_text_boxes,
    default_text_boxes_for_format,
    is_landscape_format,
    normalize_texts_boxes,
)

CROP_DEBUG = True
PREVIEW_MIN_W = 360
PREVIEW_MIN_H = 200
PORTRAIT_ASPECT_W = 9
PORTRAIT_ASPECT_H = 16
LANDSCAPE_ASPECT_W = 16
LANDSCAPE_ASPECT_H = 9


def _portrait_frame_height(width: int) -> int:
    return max(1, int(round(width * PORTRAIT_ASPECT_H / PORTRAIT_ASPECT_W)))


def _portrait_frame_width(height: int) -> int:
    return max(1, int(round(height * PORTRAIT_ASPECT_W / PORTRAIT_ASPECT_H)))


def _landscape_frame_height(width: int) -> int:
    return max(1, int(round(width * LANDSCAPE_ASPECT_H / LANDSCAPE_ASPECT_W)))


def _landscape_frame_width(height: int) -> int:
    return max(1, int(round(height * LANDSCAPE_ASPECT_W / LANDSCAPE_ASPECT_H)))
MIN_CROP = 0.05
HANDLE = 12
TEXT_BOX_COLORS = [(100, 180, 255), (255, 150, 70)]


def _parse_text_color(color) -> QColor:
    if isinstance(color, QColor):
        return color
    if isinstance(color, (list, tuple)) and len(color) >= 3:
        return QColor(int(color[0]), int(color[1]), int(color[2]))
    if isinstance(color, str):
        value = color.strip()
        if value.startswith("#") and len(value) == 7:
            return QColor(value)
    return QColor(255, 255, 255)


def _text_align_flags(align: str) -> Qt.AlignmentFlag:
    mapping = {
        "left": Qt.AlignmentFlag.AlignLeft,
        "center": Qt.AlignmentFlag.AlignHCenter,
        "right": Qt.AlignmentFlag.AlignRight,
    }
    return mapping.get((align or "center").lower(), Qt.AlignmentFlag.AlignHCenter)


def default_image_crop() -> dict:
    return {"left": 0.0, "top": 0.0, "right": 1.0, "bottom": 1.0}


def _clamp_crop(c: dict) -> dict:
    l = max(0.0, min(1.0 - MIN_CROP, c["left"]))
    t = max(0.0, min(1.0 - MIN_CROP, c["top"]))
    r = max(l + MIN_CROP, min(1.0, c["right"]))
    b = max(t + MIN_CROP, min(1.0, c["bottom"]))
    return {"left": l, "top": t, "right": r, "bottom": b}


def _crop_debug(msg: str) -> None:
    if CROP_DEBUG:
        print(f"CROP_DEBUG: {msg}")


def _image_fit_rect(pix_w: int, pix_h: int, view_w: int, view_h: int) -> QRect:
    scale = min(view_w / pix_w, view_h / pix_h)
    dw = max(1, int(pix_w * scale))
    dh = max(1, int(pix_h * scale))
    return QRect((view_w - dw) // 2, (view_h - dh) // 2, dw, dh)


def _crop_to_preview_rect(crop: dict, fit: QRect) -> QRect:
    x1 = fit.x() + int(crop["left"] * fit.width())
    y1 = fit.y() + int(crop["top"] * fit.height())
    x2 = fit.x() + int(crop["right"] * fit.width())
    y2 = fit.y() + int(crop["bottom"] * fit.height())
    return QRect(x1, y1, max(1, x2 - x1), max(1, y2 - y1))


def _crop_handles(crop_rect: QRect) -> dict[str, QRect]:
    r = crop_rect
    h = HANDLE
    return {
        "tl": QRect(r.left() - h // 2, r.top() - h // 2, h, h),
        "tr": QRect(r.right() - h // 2, r.top() - h // 2, h, h),
        "bl": QRect(r.left() - h // 2, r.bottom() - h // 2, h, h),
        "br": QRect(r.right() - h // 2, r.bottom() - h // 2, h, h),
        "left": QRect(r.left() - h // 2, r.top() + h, h, max(h, r.height() - 2 * h)),
        "right": QRect(r.right() - h // 2, r.top() + h, h, max(h, r.height() - 2 * h)),
        "top": QRect(r.left() + h, r.top() - h // 2, max(h, r.width() - 2 * h), h),
        "bottom": QRect(r.left() + h, r.bottom() - h // 2, max(h, r.width() - 2 * h), h),
        "move": QRect(r.left() + h, r.top() + h, max(h, r.width() - 2 * h), max(h, r.height() - 2 * h)),
    }


def _norm_from_preview(pos: QPoint, fit: QRect) -> tuple[float, float]:
    nx = (pos.x() - fit.x()) / fit.width()
    ny = (pos.y() - fit.y()) / fit.height()
    return max(0.0, min(1.0, nx)), max(0.0, min(1.0, ny))


class _EyeHoverButton(QLabel):
    """Eye icon that emits True/False when the pointer enters or leaves."""

    hovered_changed = pyqtSignal(bool)

    def __init__(self, parent=None):
        super().__init__("👁", parent)
        self.setToolTip("Hover to preview the final video frame (text only, no boxes)")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setFixedSize(28, 28)
        self.setStyleSheet("""
            QLabel {
                font-size: 16px;
                border-radius: 4px;
                background: #f0f0f0;
                border: 1px solid #ccc;
            }
            QLabel:hover {
                background: #e3f2fd;
                border-color: #2196F3;
            }
            QLabel:disabled {
                color: #aaa;
                background: #f5f5f5;
            }
        """)

    def enterEvent(self, event):
        if self.isEnabled():
            self.hovered_changed.emit(True)
        super().enterEvent(event)

    def leaveEvent(self, event):
        if self.isEnabled():
            self.hovered_changed.emit(False)
        super().leaveEvent(event)


class SlidePreviewWidget(QWidget):
    layout_changed = pyqtSignal()
    active_text_index_changed = pyqtSignal(int)
    voice_preview_toggle_requested = pyqtSignal()
    voice_preview_active_changed = pyqtSignal(bool)
    font_size_changed = pyqtSignal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.image_path = ""
        self.texts = ["", ""]
        self.font_name = "Arial"
        self.font_size = 32
        self.font_bold = True
        self.line_spacing = 1.2
        self.text_align = "center"
        self.text_color = "#FFFFFF"
        self.image_crop = default_image_crop()
        self.text_boxes = default_text_boxes()
        self.dual_caption = False
        self.active_text_index = 0
        self.mode = "text"
        self._dragging = False
        self._resizing = False
        self._resize_corner: str | None = None
        self._drag_box_index: int | None = None
        self._drag_offset = QPoint()
        self._crop_handle: str | None = None
        self._crop_start = default_image_crop()
        self._crop_pointer_start = QPoint()
        self._min_text = 40
        self._debug_paint_key = ""
        self._debug_load_key = ""
        self._frame_w = PREVIEW_REF_W
        self._frame_h = _portrait_frame_height(PREVIEW_REF_W)
        self.video_format_name = "TikTok Portrait (9:16)"
        self.show_final_frame = False
        self.caption_from_voice = False
        self.voice_preview_active = False
        self.playback_highlight_index = -1
        self._playback_box_states: list[tuple[bool, int]] = [(True, -1), (False, -1)]
        self._voice_player = None
        self._voice_audio_output = None
        self._voice_timer = QTimer(self)
        self._voice_timer.setInterval(33)
        self._voice_timer.timeout.connect(self._on_voice_preview_tick)
        self._voice_preview_duration = 0.0
        self._voice_preview_words: list = []
        self._voice_preview_original_text = ""
        self._pending_voice_path: str | None = None
        self._syncing_font_size = False
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setMinimumSize(PREVIEW_MIN_W, PREVIEW_MIN_H + 80)
        self._build_ui()

    def _build_ui(self) -> None:
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(4)
        bar = QHBoxLayout()
        self.btn_text = QPushButton("Move text")
        self.btn_crop = QPushButton("Crop image")
        for b in (self.btn_text, self.btn_crop):
            b.setCheckable(True)
            bar.addWidget(b)
        self.btn_text.clicked.connect(lambda: self._set_mode("text"))
        self.btn_crop.clicked.connect(self._on_crop_clicked)
        font_label = QLabel("Size:")
        font_label.setStyleSheet("color: #666; font-size: 10px;")
        bar.addWidget(font_label)
        self.preview_font_spin = QSpinBox()
        self.preview_font_spin.setRange(8, 60)
        self.preview_font_spin.setValue(self.font_size)
        self.preview_font_spin.setToolTip("Caption font size for this image")
        self.preview_font_spin.valueChanged.connect(self._on_preview_font_size_changed)
        bar.addWidget(self.preview_font_spin)
        outer.addLayout(bar)

        eye_row = QHBoxLayout()
        eye_row.setContentsMargins(0, 0, 4, 0)
        eye_label = QLabel("Final frame")
        eye_label.setStyleSheet("color: #666; font-size: 10px;")
        eye_row.addWidget(eye_label)
        eye_row.addStretch()
        self.eye_final_btn = _EyeHoverButton()
        self.eye_final_btn.hovered_changed.connect(self._on_final_preview_hover)
        eye_row.addWidget(self.eye_final_btn)
        self.btn_voice_preview = QPushButton("Preview with voice")
        self.btn_voice_preview.setToolTip("Play your recording with auto-generated captions")
        self.btn_voice_preview.clicked.connect(self.voice_preview_toggle_requested.emit)
        eye_row.addWidget(self.btn_voice_preview)
        outer.addLayout(eye_row)

        self.scroll = QScrollArea()
        self.scroll.setMinimumSize(PREVIEW_MIN_W, PREVIEW_MIN_H)
        self.scroll.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.scroll.setWidgetResizable(False)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.scroll.setStyleSheet("QScrollArea { border: none; background: #141414; }")
        self.frame_host = QWidget()
        host_layout = QVBoxLayout(self.frame_host)
        host_layout.setContentsMargins(0, 0, 0, 0)
        host_layout.setSpacing(0)
        host_row = QHBoxLayout()
        host_row.setContentsMargins(0, 0, 0, 0)
        host_row.setSpacing(0)
        host_row.addStretch()
        self.canvas = _PreviewCanvas(self)
        host_row.addWidget(self.canvas)
        host_row.addStretch()
        host_layout.addStretch()
        host_layout.addLayout(host_row)
        host_layout.addStretch()
        self.scroll.setWidget(self.frame_host)
        outer.addWidget(self.scroll, 1)
        self.hint = QLabel("")
        self.hint.setStyleSheet("color: #666; font-size: 10px;")
        self.hint.setWordWrap(True)
        outer.addWidget(self.hint)
        self._set_mode("text")

    def view_w(self) -> int:
        return self._frame_w

    def view_h(self) -> int:
        return self._frame_h

    def is_landscape_preview(self) -> bool:
        return is_landscape_format(self.video_format_name)

    def set_video_format(self, format_name: str) -> None:
        name = (format_name or "TikTok Portrait (9:16)").strip()
        if name == self.video_format_name:
            return
        self.video_format_name = name
        self._update_canvas_size()
        self._refresh_hint()
        self.canvas.update()

    def landscape_image_width_px(self) -> int:
        """Left square image panel width (matches YouTube export layout)."""
        return self.view_h()

    def _compute_frame_size(self) -> tuple[int, int]:
        """Preview frame matching the selected output format aspect ratio."""
        if self.mode == "crop":
            vw = max(PREVIEW_MIN_W, self.scroll.viewport().width())
            vh = max(PREVIEW_MIN_H, self.scroll.viewport().height())
            return vw, vh

        avail_w = max(1, self.scroll.viewport().width())
        avail_h = max(1, self.scroll.viewport().height())

        if self.is_landscape_preview():
            w = min(avail_w, _landscape_frame_width(avail_h))
            w = max(PREVIEW_MIN_W, w)
            h = _landscape_frame_height(w)
            if h > avail_h:
                h = max(PREVIEW_MIN_H, avail_h)
                w = _landscape_frame_width(h)
            return w, h

        w = min(avail_w, _portrait_frame_width(avail_h))
        w = max(PREVIEW_MIN_W, w)
        h = _portrait_frame_height(w)
        if h > avail_h:
            h = max(PREVIEW_MIN_H, avail_h)
            w = _portrait_frame_width(h)
        return w, h

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._update_canvas_size()
        self.canvas.update()

    def _on_crop_clicked(self) -> None:
        self._set_mode("text" if self.mode == "crop" else "crop")

    def set_caption_from_voice(self, enabled: bool) -> None:
        self.caption_from_voice = enabled
        self._refresh_hint()
        self.canvas.update()

    def _set_interactive_locked(self, locked: bool) -> None:
        """Disable crop/text controls while voice preview is playing."""
        for widget in (self.btn_text, self.btn_crop, self.preview_font_spin, self.eye_final_btn):
            widget.setEnabled(not locked)
        self.btn_voice_preview.setEnabled(True)

    def stop_voice_preview(self) -> None:
        was_active = self.voice_preview_active
        self.voice_preview_active = False
        self.show_final_frame = False
        self.playback_highlight_index = -1
        self._playback_box_states = [(True, -1), (False, -1)]
        self._pending_voice_path = None
        self._voice_timer.stop()
        if self._voice_player is not None:
            self._voice_player.stop()
            self._voice_player.setSource(QUrl())
        self.btn_voice_preview.setText("Preview with voice")
        self._set_interactive_locked(False)
        self._refresh_hint()
        self.canvas.update()
        if was_active:
            self.voice_preview_active_changed.emit(False)

    def start_voice_preview(
        self,
        audio_path: str,
        caption_text: str,
        duration: float,
        word_timings=None,
        original_caption: str = "",
    ) -> bool:
        if not audio_path or not os.path.exists(audio_path):
            return False
        self.stop_voice_preview()
        self.show_final_frame = True
        self.voice_preview_active = True
        self._voice_preview_duration = max(0.1, duration)
        self._voice_preview_words = list(word_timings or [])
        self._voice_preview_original_text = (original_caption or caption_text or "").strip()
        from audio_enhance import prepare_playback_audio

        self._pending_voice_path = os.path.abspath(prepare_playback_audio(audio_path))
        if self._voice_player is None:
            self._voice_audio_output = create_playback_audio_output(self)
            self._voice_player = QMediaPlayer(self)
            self._voice_player.setAudioOutput(self._voice_audio_output)
            self._voice_player.playbackStateChanged.connect(self._on_voice_player_state)
            self._voice_player.mediaStatusChanged.connect(self._on_voice_media_status)
            self._voice_player.errorOccurred.connect(self._on_voice_player_error)
        elif self._voice_audio_output is not None:
            self._voice_audio_output.setVolume(1.0)
        self._voice_player.setSource(QUrl.fromLocalFile(self._pending_voice_path))
        self._start_voice_playback_if_ready()
        self._voice_timer.start()
        self.btn_voice_preview.setText("Stop preview")
        self._set_interactive_locked(True)
        self._refresh_hint()
        self.canvas.update()
        self.voice_preview_active_changed.emit(True)
        return True

    def _start_voice_playback_if_ready(self) -> None:
        from PyQt6.QtMultimedia import QMediaPlayer

        if not self.voice_preview_active or self._voice_player is None:
            return
        if self._voice_player.mediaStatus() in (
            QMediaPlayer.MediaStatus.LoadedMedia,
            QMediaPlayer.MediaStatus.BufferedMedia,
        ):
            self._voice_player.play()

    def _on_voice_media_status(self, status) -> None:
        from PyQt6.QtMultimedia import QMediaPlayer

        if (
            self.voice_preview_active
            and self._pending_voice_path
            and status
            in (
                QMediaPlayer.MediaStatus.LoadedMedia,
                QMediaPlayer.MediaStatus.BufferedMedia,
            )
        ):
            self._start_voice_playback_if_ready()

    def _on_voice_player_state(self, state) -> None:
        from PyQt6.QtMultimedia import QMediaPlayer

        if (
            state == QMediaPlayer.PlaybackState.StoppedState
            and self.voice_preview_active
            and self._voice_player is not None
            and self._voice_player.mediaStatus() == QMediaPlayer.MediaStatus.EndOfMedia
        ):
            self.stop_voice_preview()

    def _on_voice_player_error(self, error, message: str = "") -> None:
        from PyQt6.QtMultimedia import QMediaPlayer

        if error == QMediaPlayer.Error.NoError or not self.voice_preview_active:
            return
        print(f"VOICE_DEBUG: Preview playback error ({error}): {message}")
        self.stop_voice_preview()

    def _dual_voice_preview_active(self) -> bool:
        return self.dual_caption and bool((self.texts[1] or "").strip())

    def _on_voice_preview_tick(self) -> None:
        if not self.voice_preview_active or self._voice_player is None:
            return
        from caption_playback import dual_caption_state_at_time, highlight_index_at_time

        time_sec = self._voice_player.position() / 1000.0
        if self._dual_voice_preview_active():
            self._playback_box_states = dual_caption_state_at_time(
                time_sec,
                self._voice_preview_duration,
                self.texts,
                self._voice_preview_words,
                self._voice_preview_original_text,
            )
            self.playback_highlight_index = -1
        else:
            display_text = " ".join(t.strip() for t in self.texts if t and str(t).strip())
            self.playback_highlight_index = highlight_index_at_time(
                time_sec,
                self._voice_preview_duration,
                self._voice_preview_words,
                self._voice_preview_original_text,
                display_text,
            )
            self._playback_box_states = [(True, self.playback_highlight_index), (False, -1)]
        self.canvas.update()

    def _refresh_hint(self) -> None:
        if self.voice_preview_active:
            self.hint.setText("Voice preview — captions highlight as your recording plays.")
        elif self.show_final_frame:
            self.hint.setText("Final frame preview — text as it will appear in the video.")
        elif self.mode == "crop":
            self.hint.setText(
                "Full screenshot scaled to fit. "
                "Drag yellow handles; selected area fills the video."
            )
        elif self.is_landscape_preview():
            self.hint.setText(
                "YouTube 16:9 — image on the left, captions on the right. "
                "Drag boxes to position (blue = box 1, orange = box 2)."
            )
        else:
            self.hint.setText(
                "TikTok 9:16 — drag caption boxes to position them (blue = box 1, orange = box 2). "
                "Click a box to edit its text. Use Size above to change font size."
            )
        self.btn_voice_preview.setVisible(True)

    def _on_final_preview_hover(self, active: bool) -> None:
        if self.mode != "text" or self.voice_preview_active:
            return
        self.show_final_frame = active
        self._refresh_hint()
        self.canvas.update()

    def _set_mode(self, mode: str) -> None:
        _crop_debug(f"mode change {self.mode!r} -> {mode!r} image={self.image_path!r}")
        self.mode = mode
        self.show_final_frame = False
        self._debug_paint_key = ""
        self._debug_load_key = ""
        self.btn_text.setChecked(mode == "text")
        self.btn_crop.setChecked(mode == "crop")
        self.eye_final_btn.setEnabled(mode == "text")
        if mode == "crop":
            self.scroll.verticalScrollBar().setValue(0)
            self.scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
            self.btn_crop.setText("Done cropping")
        else:
            self.scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
            self.btn_crop.setText("Crop image")
        self._refresh_hint()
        self._update_canvas_size()
        self.canvas.update()

    def _update_canvas_size(self) -> None:
        vw, ch = self._compute_frame_size()
        self._frame_w, self._frame_h = vw, ch
        self.canvas.setFixedSize(vw, ch)
        host_w = max(self.scroll.viewport().width(), vw)
        host_h = max(self.scroll.viewport().height(), ch) if self.mode == "text" else ch
        self.frame_host.setFixedSize(host_w, host_h)
        sb = self.scroll.verticalScrollBar()
        _crop_debug(
            f"canvas={vw}x{ch} viewport={self.scroll.viewport().width()}x{self.scroll.viewport().height()} "
            f"scroll_max={sb.maximum()} widget={self.width()}x{self.height()} mode={self.mode!r}"
        )

    def set_slide(
        self,
        *,
        image_path,
        texts=None,
        text=None,
        font_name,
        font_size,
        line_spacing,
        font_bold=True,
        text_align="center",
        text_color="#FFFFFF",
        image_crop=None,
        text_boxes=None,
        text_box=None,
        active_text_index=0,
        dual_caption=False,
    ) -> None:
        slide_data = {
            "texts": texts,
            "text": text,
            "text_boxes": text_boxes,
            "text_box": text_box,
            "dual_caption": dual_caption,
        }
        texts, text_boxes = normalize_texts_boxes(slide_data)
        self.dual_caption = dual_caption or (
            len(texts) > 1 and bool((texts[1] or "").strip())
        )
        _crop_debug(f"set_slide path={image_path!r} crop={image_crop} text_boxes={text_boxes}")
        self.image_path = image_path or ""
        self._debug_paint_key = ""
        self._debug_load_key = ""
        self.texts = texts
        self.font_name = font_name
        self.font_size = font_size
        self._syncing_font_size = True
        try:
            self.preview_font_spin.setValue(max(8, min(60, int(font_size))))
        finally:
            self._syncing_font_size = False
        self.font_bold = font_bold
        self.line_spacing = line_spacing
        self.text_align = (text_align or "center").lower()
        self.text_color = text_color or "#FFFFFF"
        self.active_text_index = max(0, min(NUM_TEXT_BOXES - 1, active_text_index))
        if image_crop:
            self.image_crop = _clamp_crop(dict(image_crop))
        self.text_boxes = text_boxes
        if not self.voice_preview_active:
            self.show_final_frame = False
            self._refresh_hint()
        self._update_canvas_size()
        self.canvas.update()

    def get_layout(self) -> tuple[dict, list[dict]]:
        return dict(self.image_crop), [dict(b) for b in self.text_boxes]

    def _on_preview_font_size_changed(self, value: int) -> None:
        if self._syncing_font_size:
            return
        self.font_size = value
        self.font_size_changed.emit(value)
        self.canvas.update()

    def set_active_text_index(self, index: int) -> None:
        index = max(0, min(NUM_TEXT_BOXES - 1, index))
        if index != self.active_text_index:
            self.active_text_index = index
            self.canvas.update()

    def _visible_box_indices(self) -> list[int]:
        if self.dual_caption:
            return list(range(NUM_TEXT_BOXES))
        return [0]

    def _word_offset_for_box(self, index: int) -> int:
        total = 0
        for i in range(index):
            if i < len(self.texts):
                total += len((self.texts[i] or "").split())
        return total

    def _word_count_for_box(self, index: int) -> int:
        if index < len(self.texts):
            return len((self.texts[index] or "").split())
        return 0

    def _text_rect_px(self, index: int) -> QRect:
        vw, vh = self.view_w(), self.view_h()
        box = self.text_boxes[index]
        return QRect(
            int(box["x"] * vw),
            int(box["y"] * vh),
            max(self._min_text, int(box["w"] * vw)),
            max(self._min_text, int(box["h"] * vh)),
        )

    def _norm_text_rect(self, index: int, rect: QRect) -> None:
        vw, vh = self.view_w(), self.view_h()
        self.text_boxes[index] = {
            "x": max(0.0, min(1.0, rect.x() / vw)),
            "y": max(0.0, min(1.0, rect.y() / vh)),
            "w": max(0.05, min(1.0, rect.width() / vw)),
            "h": max(0.05, min(1.0, rect.height() / vh)),
        }
        self.layout_changed.emit()

    def _emit_crop(self) -> None:
        self.layout_changed.emit()

    @staticmethod
    def _text_handles(rect: QRect) -> dict:
        s = 10
        return {
            "tl": QRect(rect.left(), rect.top(), s, s),
            "tr": QRect(rect.right() - s, rect.top(), s, s),
            "bl": QRect(rect.left(), rect.bottom() - s, s, s),
            "br": QRect(rect.right() - s, rect.bottom() - s, s, s),
        }

    def _hit_text_box(self, pos: QPoint) -> int | None:
        for i in reversed(self._visible_box_indices()):
            if self._text_rect_px(i).contains(pos):
                return i
        return None


class _PreviewCanvas(QWidget):
    def __init__(self, owner: SlidePreviewWidget):
        super().__init__(owner)
        self.owner = owner
        self.setMouseTracking(True)
        self.setAutoFillBackground(True)

    def _load_pixmap(self) -> QPixmap | None:
        ow = self.owner
        path = ow.image_path
        if not path:
            return None
        if not os.path.exists(path):
            _crop_debug(f"load_pixmap: file not found path={path!r}")
            return None
        file_bytes = os.path.getsize(path)
        reader = QImageReader(path)
        reader.setAutoTransform(True)
        reader_size = reader.size()
        pix = QPixmap(path)
        if pix.isNull():
            _crop_debug(f"load_pixmap: failed path={path!r} error={reader.errorString()!r}")
            return None
        load_key = f"{path}|{file_bytes}|{reader_size.width()}x{reader_size.height()}|{pix.width()}x{pix.height()}"
        if load_key != ow._debug_load_key:
            ow._debug_load_key = load_key
            _crop_debug(
                f"load_pixmap: {os.path.basename(path)!r} bytes={file_bytes} "
                f"reader={reader_size.width()}x{reader_size.height()} pixmap={pix.width()}x{pix.height()}"
            )
        return pix

    def _log_crop_paint(self, *, cw: int, ch: int, fit: QRect, crop_px: QRect, scaled, vw: int) -> None:
        key = (
            f"{self.owner.mode}|{self.owner.image_path}|{cw}x{ch}|{vw}|"
            f"{fit.width()}x{fit.height()}|{crop_px.width()}x{crop_px.height()}"
        )
        if key == self.owner._debug_paint_key:
            return
        self.owner._debug_paint_key = key
        scale = (vw / cw) if cw else 0
        _crop_debug(
            f"paint mode={self.owner.mode!r} source={cw}x{ch} scale={scale:.4f} "
            f"fit=({fit.x()},{fit.y()},{fit.width()}x{fit.height()}) "
            f"crop_px=({crop_px.x()},{crop_px.y()},{crop_px.width()}x{crop_px.height()}) "
            f"image_crop={self.owner.image_crop}"
        )

    def _fitted_font_size(self, p: QPainter, text: str, text_rect: QRect, base_size: int) -> int:
        """Shrink font until wrapped lines fit inside the caption box."""
        ow = self.owner
        weight = QFont.Weight.Bold if ow.font_bold else QFont.Weight.Normal
        inner = text_rect.adjusted(6, 6, -6, -6)
        size = max(8, int(base_size))
        while size >= 8:
            p.setFont(QFont(ow.font_name, size, weight))
            lines, line_height = self._word_lines_for_rect(p, text, inner)
            total_h = max(1, len(lines)) * line_height
            if total_h <= inner.height():
                return size
            size -= 1
        return 8

    def _draw_final_text(self, p: QPainter, index: int) -> None:
        """Render text as it appears in the exported video (no box chrome)."""
        ow = self.owner
        tr = ow._text_rect_px(index)
        text = ow.texts[index] if index < len(ow.texts) else ""
        if not text.strip():
            return
        weight = QFont.Weight.Bold if ow.font_bold else QFont.Weight.Normal
        text_rect = tr.adjusted(6, 6, -6, -6)
        fitted = self._fitted_font_size(p, text, tr, ow.font_size)
        p.setFont(QFont(ow.font_name, fitted, weight))
        align = _text_align_flags(ow.text_align) | Qt.AlignmentFlag.AlignVCenter | Qt.TextFlag.TextWordWrap
        fill_color = _parse_text_color(ow.text_color)
        outline_offsets = (
            (-2, -2), (-2, -1), (-2, 0), (-2, 1), (-2, 2),
            (-1, -2), (-1, -1), (-1, 0), (-1, 1), (-1, 2),
            (0, -2), (0, -1), (0, 1), (0, 2),
            (1, -2), (1, -1), (1, 0), (1, 1), (1, 2),
            (2, -2), (2, -1), (2, 0), (2, 1), (2, 2),
        )
        p.save()
        p.setClipRect(text_rect)
        try:
            if ow.voice_preview_active:
                if ow._dual_voice_preview_active():
                    if index >= len(ow._playback_box_states):
                        return
                    visible, local_idx = ow._playback_box_states[index]
                    if not visible:
                        return
                    if local_idx >= 0:
                        self._draw_highlighted_words(
                            p, text, text_rect, ow.text_align, fill_color, outline_offsets, local_idx
                        )
                        return
                elif ow.playback_highlight_index >= 0:
                    offset = ow._word_offset_for_box(index)
                    count = ow._word_count_for_box(index)
                    global_idx = ow.playback_highlight_index
                    if offset <= global_idx < offset + count:
                        local_idx = global_idx - offset
                    else:
                        local_idx = -1
                    if local_idx >= 0:
                        self._draw_highlighted_words(
                            p, text, text_rect, ow.text_align, fill_color, outline_offsets, local_idx
                        )
                        return
            p.setPen(QColor(0, 0, 0))
            for dx, dy in outline_offsets:
                p.drawText(text_rect.translated(dx, dy), align, text)
            p.setPen(fill_color)
            p.drawText(text_rect, align, text)
        finally:
            p.restore()

    def _word_lines_for_rect(self, p: QPainter, text: str, text_rect: QRect) -> tuple[list[list[str]], int]:
        metrics = p.fontMetrics()
        max_width = max(1, text_rect.width())
        line_height = int(metrics.height() * self.owner.line_spacing)
        lines: list[list[str]] = []
        for paragraph in text.split("\n"):
            words = paragraph.split()
            if not words:
                lines.append([])
                continue
            current: list[str] = []
            current_w = 0
            for word in words:
                word_w = metrics.horizontalAdvance(word + " ")
                if current and current_w + word_w > max_width:
                    lines.append(current)
                    current = [word]
                    current_w = word_w
                else:
                    current.append(word)
                    current_w += word_w
            if current:
                lines.append(current)
        return lines, line_height

    def _line_x_for_align(self, text_rect: QRect, line_width: int, text_align: str) -> int:
        align = (text_align or "center").lower()
        if align == "right":
            return text_rect.right() - line_width + 1
        if align == "left":
            return text_rect.left()
        return text_rect.left() + (text_rect.width() - line_width) // 2

    def _draw_highlighted_words(
        self,
        p: QPainter,
        text: str,
        text_rect: QRect,
        text_align: str,
        fill_color: QColor,
        outline_offsets,
        highlight_index: int,
    ) -> None:
        lines, line_height = self._word_lines_for_rect(p, text, text_rect)
        if not lines:
            return
        metrics = p.fontMetrics()
        total_h = max(1, len(lines)) * line_height
        y_start = text_rect.top() + max(0, (text_rect.height() - total_h) // 2)
        y = y_start + metrics.ascent()
        word_idx = 0
        for line_words in lines:
            if not line_words:
                y += line_height
                continue
            line_width = sum(metrics.horizontalAdvance(w + " ") for w in line_words)
            x = self._line_x_for_align(text_rect, line_width, text_align)
            for word in line_words:
                word_width = metrics.horizontalAdvance(word + " ")
                is_current = word_idx == highlight_index
                is_read = word_idx < highlight_index
                color = fill_color
                if is_current:
                    color = QColor(255, 230, 80)
                elif is_read:
                    color = QColor(fill_color.red(), fill_color.green(), fill_color.blue(), 180)
                for dx, dy in outline_offsets:
                    p.setPen(QColor(0, 0, 0))
                    p.drawText(x + dx, y + dy, word)
                p.setPen(color)
                p.drawText(x, y, word)
                if is_current:
                    glow = QColor(255, 230, 80, 90)
                    p.fillRect(x - 2, y - metrics.ascent(), word_width, metrics.height(), glow)
                x += word_width
                word_idx += 1
            y += line_height

    def _draw_text_box(self, p: QPainter, index: int) -> None:
        ow = self.owner
        tr = ow._text_rect_px(index)
        text = ow.texts[index] if index < len(ow.texts) else ""

        if ow.voice_preview_active:
            if text.strip():
                self._draw_final_text(p, index)
            return

        if text.strip():
            self._draw_final_text(p, index)

        color = TEXT_BOX_COLORS[index]
        active = index == ow.active_text_index
        if ow.show_final_frame:
            pen_width = 2
            box_alpha = 35
        else:
            pen_width = 3 if active else 2
            box_alpha = 100 if active else 60
        p.setBrush(QBrush(QColor(0, 0, 0, box_alpha)))
        p.setPen(QPen(QColor(*color), pen_width))
        p.drawRect(tr)
        label = f"{index + 1}"
        p.setPen(QColor(*color))
        p.setFont(QFont("Arial", 10, QFont.Weight.Bold))
        p.drawText(tr.adjusted(4, 2, -4, -4), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop, label)
        if active:
            for r in ow._text_handles(tr).values():
                p.fillRect(r, QColor(*color))

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.fillRect(self.rect(), QColor(20, 20, 20))
        ow = self.owner
        vw, vh = ow.view_w(), ow.view_h()
        pix = self._load_pixmap()

        if pix:
            cr = ow.image_crop
            cw, ch = pix.width(), pix.height()
            sx = int(cr["left"] * cw)
            sy = int(cr["top"] * ch)
            sw = max(1, int((cr["right"] - cr["left"]) * cw))
            sh = max(1, int((cr["bottom"] - cr["top"]) * ch))
            cropped = pix.copy(sx, sy, sw, sh)

            if ow.mode == "crop":
                fit = _image_fit_rect(cw, ch, vw, vh)
                full_scaled = pix.scaled(
                    fit.size(),
                    Qt.AspectRatioMode.IgnoreAspectRatio,
                    Qt.TransformationMode.SmoothTransformation,
                )
                crop_px = _crop_to_preview_rect(cr, fit)
                self._log_crop_paint(cw=cw, ch=ch, fit=fit, crop_px=crop_px, scaled=full_scaled, vw=vw)
                p.drawPixmap(fit.topLeft(), full_scaled)
                p.setPen(QPen(QColor(255, 210, 0), 3))
                p.setBrush(Qt.BrushStyle.NoBrush)
                p.drawRect(crop_px)
                for name, hr in _crop_handles(crop_px).items():
                    if name == "move":
                        continue
                    p.fillRect(hr, QColor(255, 210, 0))
            else:
                if ow.is_landscape_preview():
                    img_side = ow.landscape_image_width_px()
                    stretched = cropped.scaled(
                        img_side,
                        img_side,
                        Qt.AspectRatioMode.IgnoreAspectRatio,
                        Qt.TransformationMode.SmoothTransformation,
                    )
                    p.drawPixmap(0, 0, stretched)
                    if img_side < vw:
                        p.fillRect(img_side, 0, vw - img_side, vh, QColor(28, 28, 28))
                        p.setPen(QPen(QColor(70, 70, 70), 1))
                        p.drawLine(img_side, 0, img_side, vh)
                else:
                    stretched = cropped.scaled(
                        vw,
                        vh,
                        Qt.AspectRatioMode.IgnoreAspectRatio,
                        Qt.TransformationMode.SmoothTransformation,
                    )
                    p.drawPixmap(0, 0, stretched)
        else:
            p.setPen(QColor(180, 180, 180))
            p.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, "Add a screenshot")

        if ow.mode == "text":
            for i in ow._visible_box_indices():
                self._draw_text_box(p, i)
        p.end()

    def _crop_hit(self, pos: QPoint) -> str | None:
        pix = self._load_pixmap()
        if not pix:
            return None
        vw, vh = self.owner.view_w(), self.owner.view_h()
        fit = _image_fit_rect(pix.width(), pix.height(), vw, vh)
        crop_px = _crop_to_preview_rect(self.owner.image_crop, fit)
        handles = _crop_handles(crop_px)
        for name in ("tl", "tr", "bl", "br", "left", "right", "top", "bottom"):
            if handles[name].contains(pos):
                return name
        if handles["move"].contains(pos):
            return "move"
        return None

    def _apply_crop_drag(self, pos: QPoint) -> None:
        ow = self.owner
        pix = self._load_pixmap()
        if not pix or not ow._crop_handle:
            return
        vw, vh = ow.view_w(), ow.view_h()
        fit = _image_fit_rect(pix.width(), pix.height(), vw, vh)
        nx, ny = _norm_from_preview(pos, fit)
        sx, sy = _norm_from_preview(ow._crop_pointer_start, fit)
        c = dict(ow._crop_start)
        dx = nx - sx
        dy = ny - sy
        h = ow._crop_handle

        if h == "move":
            w = c["right"] - c["left"]
            ht = c["bottom"] - c["top"]
            l = max(0.0, min(1.0 - w, c["left"] + dx))
            t = max(0.0, min(1.0 - ht, c["top"] + dy))
            c = {"left": l, "top": t, "right": l + w, "bottom": t + ht}
        elif h == "left":
            c["left"] = min(nx, c["right"] - MIN_CROP)
        elif h == "right":
            c["right"] = max(nx, c["left"] + MIN_CROP)
        elif h == "top":
            c["top"] = min(ny, c["bottom"] - MIN_CROP)
        elif h == "bottom":
            c["bottom"] = max(ny, c["top"] + MIN_CROP)
        elif h == "tl":
            c["left"] = min(nx, c["right"] - MIN_CROP)
            c["top"] = min(ny, c["bottom"] - MIN_CROP)
        elif h == "tr":
            c["right"] = max(nx, c["left"] + MIN_CROP)
            c["top"] = min(ny, c["bottom"] - MIN_CROP)
        elif h == "bl":
            c["left"] = min(nx, c["right"] - MIN_CROP)
            c["bottom"] = max(ny, c["top"] + MIN_CROP)
        elif h == "br":
            c["right"] = max(nx, c["left"] + MIN_CROP)
            c["bottom"] = max(ny, c["top"] + MIN_CROP)

        ow.image_crop = _clamp_crop(c)
        ow._emit_crop()

    def _begin_text_drag(self, pos: QPoint, box_index: int) -> bool:
        ow = self.owner
        tr = ow._text_rect_px(box_index)
        if box_index != ow.active_text_index:
            ow.active_text_index = box_index
            ow.active_text_index_changed.emit(box_index)
        for corner, r in ow._text_handles(tr).items():
            if r.contains(pos):
                ow._resizing = True
                ow._resize_corner = corner
                ow._drag_box_index = box_index
                ow._drag_offset = pos
                return True
        if tr.contains(pos):
            ow._dragging = True
            ow._drag_box_index = box_index
            ow._drag_offset = pos - tr.topLeft()
            return True
        return False

    def mousePressEvent(self, event):
        ow = self.owner
        pos = event.pos()
        if ow.mode == "text" and not ow.voice_preview_active:
            hit = ow._hit_text_box(pos)
            if hit is not None and self._begin_text_drag(pos, hit):
                return
        if ow.mode == "crop":
            hit = self._crop_hit(pos)
            if hit:
                ow._crop_handle = hit
                ow._crop_pointer_start = pos
                ow._crop_start = dict(ow.image_crop)
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        ow = self.owner
        pos = event.pos()
        box_index = ow._drag_box_index
        if ow._resizing and ow._resize_corner is not None and box_index is not None:
            tr = ow._text_rect_px(box_index)
            old = QRect(tr)
            delta = pos - ow._drag_offset
            ow._drag_offset = pos
            corner = ow._resize_corner
            if corner == "br":
                tr.setWidth(max(ow._min_text, old.width() + delta.x()))
                tr.setHeight(max(ow._min_text, old.height() + delta.y()))
            elif corner == "bl":
                tr.setLeft(min(old.right() - ow._min_text, old.left() + delta.x()))
                tr.setHeight(max(ow._min_text, old.height() + delta.y()))
            elif corner == "tr":
                tr.setWidth(max(ow._min_text, old.width() + delta.x()))
                tr.setTop(min(old.bottom() - ow._min_text, old.top() + delta.y()))
            elif corner == "tl":
                tr.setLeft(min(old.right() - ow._min_text, old.left() + delta.x()))
                tr.setTop(min(old.bottom() - ow._min_text, old.top() + delta.y()))
            ow._norm_text_rect(box_index, tr.intersected(self.rect()))
            self.update()
        elif ow._dragging and box_index is not None:
            tr = ow._text_rect_px(box_index)
            tr.moveTopLeft(pos - ow._drag_offset)
            ow._norm_text_rect(box_index, tr.intersected(self.rect()))
            self.update()
        elif ow._crop_handle:
            self._apply_crop_drag(pos)
            self.update()
        elif ow.mode == "crop":
            hit = self._crop_hit(pos)
            cursors = {
                "left": Qt.CursorShape.SizeHorCursor,
                "right": Qt.CursorShape.SizeHorCursor,
                "top": Qt.CursorShape.SizeVerCursor,
                "bottom": Qt.CursorShape.SizeVerCursor,
                "tl": Qt.CursorShape.SizeFDiagCursor,
                "br": Qt.CursorShape.SizeFDiagCursor,
                "tr": Qt.CursorShape.SizeBDiagCursor,
                "bl": Qt.CursorShape.SizeBDiagCursor,
                "move": Qt.CursorShape.SizeAllCursor,
            }
            self.setCursor(cursors.get(hit, Qt.CursorShape.ArrowCursor))
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        ow = self.owner
        ow._dragging = False
        ow._resizing = False
        ow._resize_corner = None
        ow._drag_box_index = None
        ow._crop_handle = None
        self.setCursor(Qt.CursorShape.ArrowCursor)
        super().mouseReleaseEvent(event)

    def wheelEvent(self, event):
        super().wheelEvent(event)
