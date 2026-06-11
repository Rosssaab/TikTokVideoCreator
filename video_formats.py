"""
Video Format Handlers for Desktop Video Uploader Application
"""

from abc import ABC, abstractmethod
from PyQt6.QtCore import QRect, QPoint
from PyQt6.QtGui import QFont, QPainter, QColor, QPen, QBrush
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

class VideoFormat(ABC):
    """Abstract base class for video formats"""
    
    def __init__(self, name, width, height, aspect_ratio):
        self.name = name
        self.width = width
        self.height = height
        self.aspect_ratio = aspect_ratio
    
    @abstractmethod
    def get_preview_size(self, max_width=400):
        """Get preview size maintaining aspect ratio"""
        pass
    
    @abstractmethod
    def calculate_text_area(self, image_height):
        """Calculate text area position and size"""
        pass
    
    @abstractmethod
    def render_text(self, frame, text, font, font_size, line_spacing, text_color=(255, 255, 255)):
        """Render text on the frame according to format rules"""
        pass
    
    @abstractmethod
    def get_text_margins(self):
        """Get text margins for this format"""
        pass
    
    @abstractmethod
    def calculate_image_area(self):
        """Calculate image area position and size"""
        pass

class TikTokPortraitFormat(VideoFormat):
    """TikTok Portrait format (9:16 aspect ratio)"""
    
    def __init__(self):
        super().__init__("TikTok Portrait (9:16)", 1080, 1920, "9:16")
    
    def get_preview_size(self, max_width=400):
        """Get preview size maintaining 9:16 aspect ratio"""
        preview_width = max_width
        preview_height = int(preview_width * (1920/1080))  # 711px
        return preview_width, preview_height
    
    def calculate_text_area(self, image_height):
        """Calculate text area for portrait format - text below image"""
        # Image takes top half, text takes bottom half
        text_area_y = image_height
        text_area_height = self.height - image_height
        return text_area_y, text_area_height
    
    def render_text(self, frame, text, font, font_size, line_spacing, text_color=(255, 255, 255)):
        """Render text below image with proper margins"""
        # Image takes top half
        image_height = self.height // 2
        text_area_y = image_height + 20  # Start 20px below image
        
        # Word wrap with margins
        max_line_width = self.width - 80  # 40px margin on each side
        
        # Split text into lines
        lines = self._wrap_text(text, font, max_line_width)
        
        # Calculate line height
        line_height = int(font_size * line_spacing)
        
        # Draw each line
        for i, line in enumerate(lines):
            if line.strip():
                # Calculate text position
                bbox = frame.textbbox((0, 0), line, font=font)
                text_width = bbox[2] - bbox[0]
                text_x = (self.width - text_width) // 2
                text_y = text_area_y + (i * line_height)
                
                # Check if line would go beyond bottom margin
                if text_y + line_height > self.height - 10:
                    break
                
                # Draw text with outline
                outline_color = (0, 0, 0)
                for dx in [-3, -2, -1, 0, 1, 2, 3]:
                    for dy in [-3, -2, -1, 0, 1, 2, 3]:
                        if dx != 0 or dy != 0:
                            frame.text((text_x + dx, text_y + dy), line, font=font, fill=outline_color)
                
                # Draw main text
                frame.text((text_x, text_y), line, font=font, fill=text_color)
    
    def get_text_margins(self):
        """Get text margins for portrait format"""
        return 40, 40  # left/right margins
    
    def calculate_image_area(self):
        """Calculate image area for TikTok portrait format - image takes top half"""
        # Image takes top half (1080x1080)
        image_y = 0  # Start from the very top
        image_height = self.width  # 1080px (square)
        image_width = self.width  # 1080px (full width)
        return image_y, image_height, image_width
    
    def _wrap_text(self, text, font, max_width):
        """Word wrap text to fit within max_width"""
        words = text.split()
        lines = []
        current_line = ""
        
        for word in words:
            test_line = current_line + " " + word if current_line else word
            bbox = font.getbbox(test_line)
            text_width = bbox[2] - bbox[0]
            
            if text_width <= max_width:
                current_line = test_line
            else:
                if current_line:
                    lines.append(current_line)
                current_line = word
        
        if current_line:
            lines.append(current_line)
        
        return lines

class InstagramSquareFormat(VideoFormat):
    """Instagram Square format (1:1 aspect ratio)"""
    
    def __init__(self):
        super().__init__("Instagram Square (1:1)", 1080, 1080, "1:1")
    
    def get_preview_size(self, max_width=400):
        """Get preview size maintaining 1:1 aspect ratio"""
        preview_width = max_width
        preview_height = max_width  # Square
        return preview_width, preview_height
    
    def calculate_text_area(self, image_height):
        """Calculate text area for square format - text overlay on bottom of image"""
        # Text overlays on bottom portion of image
        text_area_height = 200  # Fixed height for text overlay
        text_area_y = self.height - text_area_height
        return text_area_y, text_area_height
    
    def render_text(self, frame, text, font, font_size, line_spacing, text_color=(255, 255, 255)):
        """Render text as single line overlay on bottom of image"""
        # Text overlays on bottom portion
        text_area_y = self.height - 200  # 200px from bottom
        
        # For square format, render as single line with ellipsis if needed
        max_line_width = self.width - 60  # 30px margin on each side
        
        # Truncate text to fit on single line
        truncated_text = self._truncate_text(text, font, max_line_width)
        
        # Calculate text position
        bbox = frame.textbbox((0, 0), truncated_text, font=font)
        text_width = bbox[2] - bbox[0]
        text_x = (self.width - text_width) // 2
        text_y = text_area_y + 50  # Center vertically in text area
        
        # Draw semi-transparent background for text
        bg_rect = [
            text_x - 20, text_y - 10,
            text_width + 40, font_size + 20
        ]
        bg_color = (0, 0, 0, 180)  # Semi-transparent black
        frame.rectangle(bg_rect, fill=bg_color)
        
        # Draw text
        frame.text((text_x, text_y), truncated_text, font=font, fill=text_color)
    
    def get_text_margins(self):
        """Get text margins for square format"""
        return 30, 30  # left/right margins
    
    def calculate_image_area(self):
        """Calculate image area for Instagram square format - image fills entire frame"""
        # Image fills entire frame (1080x1080)
        image_y = 0  # Start from the very top
        image_height = self.height  # 1080px (full height)
        image_width = self.width  # 1080px (full width)
        return image_y, image_height, image_width
    
    def _truncate_text(self, text, font, max_width):
        """Truncate text to fit on single line with ellipsis"""
        if not text:
            return ""
        
        # Try full text first
        bbox = font.getbbox(text)
        if bbox[2] - bbox[0] <= max_width:
            return text
        
        # Add ellipsis and truncate
        ellipsis = "..."
        ellipsis_bbox = font.getbbox(ellipsis)
        ellipsis_width = ellipsis_bbox[2] - ellipsis_bbox[0]
        
        available_width = max_width - ellipsis_width
        
        # Binary search for the right length
        left, right = 0, len(text)
        while left < right:
            mid = (left + right + 1) // 2
            test_text = text[:mid]
            bbox = font.getbbox(test_text)
            text_width = bbox[2] - bbox[0]
            
            if text_width <= available_width:
                left = mid
            else:
                right = mid - 1
        
        return text[:left] + ellipsis

class YouTubeLandscapeFormat(VideoFormat):
    """YouTube Landscape format (16:9 aspect ratio)"""
    
    def __init__(self):
        super().__init__("YouTube Landscape (16:9)", 1920, 1080, "16:9")
    
    def get_preview_size(self, max_width=400):
        """Get preview size maintaining 16:9 aspect ratio"""
        preview_width = max_width
        preview_height = int(preview_width * (1080/1920))  # 225px
        return preview_width, preview_height
    
    def calculate_text_area(self, image_height):
        """Calculate text area for landscape format - text overlay on bottom"""
        # Text overlays on bottom portion of image
        text_area_height = 150  # Fixed height for text overlay
        text_area_y = self.height - text_area_height
        return text_area_y, text_area_height
    
    def render_text(self, frame, text, font, font_size, line_spacing, text_color=(255, 255, 255)):
        """Render text overlay on bottom of landscape video"""
        # Text overlays on bottom portion
        text_area_y = self.height - 150  # 150px from bottom
        
        # Word wrap with margins
        max_line_width = self.width - 100  # 50px margin on each side
        
        # Split text into lines (max 2 lines for landscape)
        lines = self._wrap_text(text, font, max_line_width)[:2]
        
        # Calculate line height
        line_height = int(font_size * line_spacing)
        
        # Draw each line
        for i, line in enumerate(lines):
            if line.strip():
                # Calculate text position
                bbox = frame.textbbox((0, 0), line, font=font)
                text_width = bbox[2] - bbox[0]
                text_x = (self.width - text_width) // 2
                text_y = text_area_y + 30 + (i * line_height)
                
                # Draw semi-transparent background for text
                bg_rect = [
                    text_x - 15, text_y - 5,
                    text_width + 30, font_size + 10
                ]
                bg_color = (0, 0, 0, 180)  # Semi-transparent black
                frame.rectangle(bg_rect, fill=bg_color)
                
                # Draw text
                frame.text((text_x, text_y), line, font=font, fill=text_color)
    
    def get_text_margins(self):
        """Get text margins for landscape format"""
        return 50, 50  # left/right margins
    
    def calculate_image_area(self):
        """Calculate image area for YouTube landscape format - image takes left 60%"""
        # Image takes left 60% (1152x1080)
        image_y = 0  # Start from the very top
        image_height = self.height  # 1080px (full height)
        image_width = int(self.width * 0.6)  # 1152px (60% of width)
        return image_y, image_height, image_width
    
    def _wrap_text(self, text, font, max_width):
        """Word wrap text to fit within max_width"""
        words = text.split()
        lines = []
        current_line = ""
        
        for word in words:
            test_line = current_line + " " + word if current_line else word
            bbox = font.getbbox(test_line)
            text_width = bbox[2] - bbox[0]
            
            if text_width <= max_width:
                current_line = test_line
            else:
                if current_line:
                    lines.append(current_line)
                current_line = word
        
        if current_line:
            lines.append(current_line)
        
        return lines

OUTPUT_QUALITY_CHOICES = [
    ('low', '540p — Smaller files'),
    ('medium', '720p — TikTok recommended'),
    ('high', '1080p — Full HD'),
    ('ultra', '1080p — Best encoding'),
]

_PORTRAIT_OUTPUT_DIMS = {
    'low': (540, 960),
    'medium': (720, 1280),
    'high': (1080, 1920),
    'ultra': (1080, 1920),
}
_SQUARE_OUTPUT_DIMS = {
    'low': (540, 540),
    'medium': (720, 720),
    'high': (1080, 1080),
    'ultra': (1080, 1080),
}
_LANDSCAPE_OUTPUT_DIMS = {
    'low': (960, 540),
    'medium': (1280, 720),
    'high': (1920, 1080),
    'ultra': (1920, 1080),
}


def normalize_output_quality(quality: str) -> str:
    """Map saved/display quality values to low|medium|high|ultra."""
    q = (quality or 'medium').strip().lower()
    if q in _PORTRAIT_OUTPUT_DIMS:
        return q
    if '540' in q or q == 'low':
        return 'low'
    if '720' in q or q == 'medium':
        return 'medium'
    if q == 'ultra':
        return 'ultra'
    if '1080' in q or q == 'high':
        return 'high'
    return 'medium'


def resolve_output_dimensions(format_name: str, quality: str = 'medium') -> tuple[int, int]:
    """Return (width, height) for the selected format and output quality preset."""
    q = normalize_output_quality(quality)
    name = format_name or 'TikTok Portrait (9:16)'
    if 'Portrait' in name or '9:16' in name:
        return _PORTRAIT_OUTPUT_DIMS[q]
    if 'Square' in name or '1:1' in name:
        return _SQUARE_OUTPUT_DIMS[q]
    if 'Landscape' in name or '16:9' in name:
        return _LANDSCAPE_OUTPUT_DIMS[q]
    return _PORTRAIT_OUTPUT_DIMS[q]


def get_encoding_crf(quality: str = 'medium') -> int:
    """x264 CRF for final MP4 encode (lower = better quality, larger file)."""
    return {'low': 28, 'medium': 23, 'high': 20, 'ultra': 18}[normalize_output_quality(quality)]


def get_encoding_preset(quality: str = 'medium') -> str:
    """x264 preset — faster presets trade compression for encode speed."""
    q = normalize_output_quality(quality)
    if q in ('low', 'medium'):
        return 'ultrafast'
    if q == 'high':
        return 'fast'
    return 'medium'


class VideoFormatManager:
    """Manager for different video formats"""
    
    def __init__(self):
        self.formats = {
            'TikTok Portrait (9:16)': TikTokPortraitFormat(),
            'Instagram Square (1:1)': InstagramSquareFormat(),
            'YouTube Landscape (16:9)': YouTubeLandscapeFormat()
        }
        self.current_format = self.formats['TikTok Portrait (9:16)']
    
    def get_format(self, format_name):
        """Get format by name"""
        return self.formats.get(format_name, self.formats['TikTok Portrait (9:16)'])
    
    def set_current_format(self, format_name):
        """Set current format"""
        self.current_format = self.get_format(format_name)
    
    def get_current_format(self):
        """Get current format"""
        return self.current_format
    
    def get_format_names(self):
        """Get list of available format names"""
        return list(self.formats.keys())
