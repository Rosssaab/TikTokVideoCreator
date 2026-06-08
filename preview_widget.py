"""
Preview Widget for Desktop Video Uploader Application
"""

import os
from PyQt6.QtWidgets import QWidget, QVBoxLayout, QLabel, QFrame, QSizePolicy
from PyQt6.QtCore import Qt, QRect, QPoint, QSize
from PyQt6.QtGui import QPixmap, QPainter, QFont, QColor, QPen, QBrush, QCursor

class PreviewFrame(QFrame):
    """Custom preview frame that handles text area painting"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.text_rect = QRect(20, 320, 200, 100)
        self.groups_data = []
        self.active_group_index = -1
        self.dragging_text = False
        self.drag_start_pos = None
        self.resizing_text = False
        self.resize_corner = None  # Track which corner is being resized
        self.resize_handle_size = 10
        self.min_text_width = 120  # Increased from 80 for better text display
        self.min_text_height = 60  # Increased from 40 for better text display
        self.text_padding = 8  # Reduced padding around text
        # Calculate image height to match video proportions (square image)
        # Video is 1080x1920, with 1080x1080 square image (top 1080px)
        # Preview is 400px wide, so image should be 400x400px (square)
        self.current_image_height = 400  # Square image, matching video output
        
    def set_data(self, groups_data, active_group_index):
        """Set the data for painting"""
        self.groups_data = groups_data
        self.active_group_index = active_group_index
        self.update_text_area_size()
        self.maximize_text_area()  # Auto-maximize when group is selected
        self.update()
        
    def maximize_text_area(self):
        """Maximize the text area to fill the bottom half of the preview"""
        if self.active_group_index >= 0 and self.active_group_index < len(self.groups_data):
            group_data = self.groups_data[self.active_group_index]
            text = group_data.get('text', '')
            if text:
                frame_rect = self.rect()
                if not frame_rect.isEmpty():
                    # Calculate the bottom half area (below the actual image height)
                    # Fill the ENTIRE bottom half with NO margins for maximum text area
                    x = 0  # No left margin - use full width
                    y = self.current_image_height  # Start right below the actual image
                    width = frame_rect.width()  # Full width - no margins
                    height = frame_rect.height() - self.current_image_height  # All remaining height
                    
                    print(f"DEBUG: Maximizing text area to fill: {width}x{height} (image height: {self.current_image_height})")
                    
                    # Update the text rectangle to fill the bottom half completely
                    self.text_rect = QRect(x, y, width, height)
                    
                    # Ensure it stays within bounds
                    self.constrain_text_area_to_bounds()
                
    def update_text_area_size(self):
        """Update text area size to fit the text content (but don't override maximize)"""
        if self.active_group_index >= 0 and self.active_group_index < len(self.groups_data):
            group_data = self.groups_data[self.active_group_index]
            text = group_data.get('text', '')
            if text:
                # Always update text area size when called, regardless of current size
                # This ensures font scaling works when manually resizing
                lines = text.split('\n')
                max_line_length = max(len(line) for line in lines) if lines else 0
                num_lines = len(lines)
                
                # Estimate text dimensions (approximate character width and line height)
                estimated_char_width = 10  # Reduced character width estimate
                estimated_line_height = 16  # Reduced line height estimate
                
                # Calculate required width and height with minimal padding
                required_width = max(self.min_text_width, max_line_length * estimated_char_width + self.text_padding)
                required_height = max(self.min_text_height, num_lines * estimated_line_height + self.text_padding)
                
                # Only auto-resize if the current size is significantly different from required
                current_width = self.text_rect.width()
                current_height = self.text_rect.height()
                
                # If current size is much smaller than required, expand it
                if current_width < required_width * 0.8 or current_height < required_height * 0.8:
                    # Update text rectangle size while keeping current position
                    current_pos = self.text_rect.topLeft()
                    new_width = max(required_width, current_width)
                    new_height = max(required_height, current_height)
                    self.text_rect.setSize(QSize(new_width, new_height))
                    self.text_rect.moveTopLeft(current_pos)
                    
                    # Ensure text area stays within bounds
                    self.constrain_text_area_to_bounds()
                
    def constrain_text_area_to_bounds(self):
        """Ensure text area stays within frame bounds and allows dragging to the very bottom"""
        frame_rect = self.rect()
        if frame_rect.isEmpty():
            return
            
        # Allow text area to use the full frame width and height
        # Only leave minimal space for resize handles
        handle_space = self.resize_handle_size
        
        # Constrain position - allow full width usage
        min_x = 0  # Allow going to the very left edge
        max_x = frame_rect.width() - self.text_rect.width()
        min_y = self.current_image_height  # Start right below the actual image
        max_y = frame_rect.height() - self.text_rect.height()  # Allow going to the very bottom
        
        # Adjust if text area is too wide or tall for frame
        if self.text_rect.width() > frame_rect.width():
            self.text_rect.setWidth(frame_rect.width())
            max_x = 0
            
        if self.text_rect.height() > frame_rect.height() - self.current_image_height:  # Use actual image height
            self.text_rect.setHeight(frame_rect.height() - self.current_image_height)
            max_y = self.current_image_height
            
        # Constrain position
        new_x = max(min_x, min(max_x, self.text_rect.x()))
        new_y = max(min_y, min(max_y, self.text_rect.y()))
        self.text_rect.moveTopLeft(QPoint(new_x, new_y))
        
    def set_text_rect(self, text_rect):
        """Update the text rectangle position/size"""
        self.text_rect = text_rect
        self.update()
        
    def get_resize_handle_rect(self):
        """Get the resize handle rectangle for the bottom-right corner"""
        return QRect(self.text_rect.right() - self.resize_handle_size, 
                    self.text_rect.bottom() - self.resize_handle_size,
                    self.resize_handle_size, self.resize_handle_size)
    
    def get_corner_resize_handles(self):
        """Get resize handle rectangles for all four corners"""
        handles = {}
        size = self.resize_handle_size
        
        # Top-left corner
        handles['top_left'] = QRect(self.text_rect.left(), 
                                   self.text_rect.top(), 
                                   size, size)
        
        # Top-right corner  
        handles['top_right'] = QRect(self.text_rect.right() - size, 
                                    self.text_rect.top(), 
                                    size, size)
        
        # Bottom-left corner
        handles['bottom_left'] = QRect(self.text_rect.left(), 
                                      self.text_rect.bottom() - size, 
                                      size, size)
        
        # Bottom-right corner
        handles['bottom_right'] = QRect(self.text_rect.right() - size, 
                                       self.text_rect.bottom() - size, 
                                       size, size)
        
        return handles
        
    def paintEvent(self, event):
        """Custom paint event to draw the draggable text area on top"""
        super().paintEvent(event)
        
        print(f"DEBUG: paintEvent called, active_group_index={self.active_group_index}")
        
        # Only draw if we have an active group
        if self.active_group_index >= 0 and self.active_group_index < len(self.groups_data):
            group_data = self.groups_data[self.active_group_index]
            text = group_data.get('text', '')
            font_name = group_data.get('font', 'Arial')  # Get font from group data
            font_size = group_data.get('font_size', 80)  # Get font size from group data
            line_spacing = group_data.get('line_spacing', 1.2)  # Get line spacing from group data
            if text:
                # Get the painter for this frame
                painter = QPainter(self)
                painter.setRenderHint(QPainter.RenderHint.Antialiasing)
                painter.setRenderHint(QPainter.RenderHint.TextAntialiasing)  # Enable text antialiasing
                
                # Draw the text area background (semi-transparent blue)
                painter.setBrush(QBrush(QColor(100, 150, 255, 180)))  # Semi-transparent blue
                painter.setPen(QPen(QColor(50, 100, 200), 2))  # Darker blue border
                painter.drawRect(self.text_rect)
                
                # Calculate font size based on text area size
                # Use almost the entire area for text - minimal padding
                area_width = self.text_rect.width() - 4
                area_height = self.text_rect.height() - 4
                
                # Create a test font to measure text dimensions accurately
                test_font = QFont(font_name, 12)
                painter.setFont(test_font)
                font_metrics = painter.fontMetrics()
                
                # Implement aggressive word wrapping to use full width
                lines = text.split('\n')
                wrapped_lines = []
                
                for line in lines:
                    if line.strip():  # Skip empty lines
                        words = line.split()
                        if not words:
                            continue
                            
                        current_line = words[0]  # Start with first word
                        
                        for i in range(1, len(words)):
                            word = words[i]
                            test_line = current_line + " " + word
                            
                            # Use actual font metrics for accurate width measurement
                            text_width = font_metrics.horizontalAdvance(test_line)
                            
                            if text_width <= area_width:
                                # Word fits, add it to current line
                                current_line = test_line
                            else:
                                # Word doesn't fit, save current line and start new one
                                if current_line:
                                    wrapped_lines.append(current_line)
                                current_line = word
                        
                        # Don't forget the last line
                        if current_line:
                            wrapped_lines.append(current_line)
                
                # If no wrapped lines, add empty line to prevent errors
                if not wrapped_lines:
                    wrapped_lines = [""]
                
                # If no wrapped lines, add empty line to prevent errors
                if not wrapped_lines:
                    wrapped_lines = [""]
                
                if not wrapped_lines:
                    wrapped_lines = [""]
                

                
                # Use the font size from the slider instead of calculating it
                print(f"DEBUG: Using font size from slider: {font_size}")
                print(f"DEBUG: Text area size: {area_width}x{area_height}")
                print(f"DEBUG: Number of wrapped lines: {len(wrapped_lines)}")
                print(f"DEBUG: Wrapped lines: {wrapped_lines}")
                print(f"DEBUG: Font name: {font_name}")
                
                # Set the font with the size from the slider
                painter.setFont(QFont(font_name, font_size, QFont.Weight.Bold))
                painter.setPen(QPen(QColor(255, 255, 255)))  # White text
                
                # Get updated font metrics for the optimal font size
                font_metrics = painter.fontMetrics()
                base_line_height = font_metrics.height()
                line_height = int(base_line_height * line_spacing)  # Apply line spacing multiplier
                
                # Calculate positioning to center text both horizontally and vertically
                total_text_height = line_height * len(wrapped_lines)
                
                # Center text vertically within the text area
                start_y = self.text_rect.y() + (area_height - total_text_height) // 2
                
                for i, line in enumerate(wrapped_lines):
                    if line.strip():  # Only draw non-empty lines
                        # Center text horizontally within the text area
                        text_width = font_metrics.horizontalAdvance(line)
                        # Use the full text rect width for centering, not the padded area_width
                        text_x = self.text_rect.x() + (self.text_rect.width() - text_width) // 2
                        text_y = start_y + i * line_height
                        
                        # Draw text with proper positioning
                        painter.drawText(text_x, text_y + font_metrics.ascent(), line)
                
                # Draw resize handles on all four corners
                corner_handles = self.get_corner_resize_handles()
                for corner, handle_rect in corner_handles.items():
                    painter.setBrush(QBrush(QColor(50, 100, 200)))  # Darker blue
                    painter.setPen(QPen(QColor(255, 255, 255), 1))  # White border
                    painter.drawRect(handle_rect)
                    
                    # Draw diagonal lines on each corner handle
                    painter.setPen(QPen(QColor(255, 255, 255), 2))
                    painter.drawLine(handle_rect.left() + 3, handle_rect.top() + 3, 
                                   handle_rect.right() - 3, handle_rect.bottom() - 3)
                    painter.drawLine(handle_rect.left() + 3, handle_rect.bottom() - 3, 
                                   handle_rect.right() - 3, handle_rect.top() + 3)
                
                painter.end()
                
    def mousePressEvent(self, event):
        """Handle mouse press events for dragging and resizing"""
        if event.button() == Qt.MouseButton.LeftButton:
            # Check if clicking on any resize handle
            corner_handles = self.get_corner_resize_handles()
            clicked_corner = None
            
            for corner, handle_rect in corner_handles.items():
                if handle_rect.contains(event.pos()):
                    clicked_corner = corner
                    break
            
            if clicked_corner:
                # Start resizing from the clicked corner
                self.resizing_text = True
                self.resize_corner = clicked_corner
                self.drag_start_pos = event.pos()
                self.setCursor(Qt.CursorShape.SizeFDiagCursor)  # Resize cursor
            elif self.text_rect.contains(event.pos()):
                # Start dragging the text area
                self.dragging_text = True
                self.drag_start_pos = event.pos() - self.text_rect.topLeft()
                self.setCursor(Qt.CursorShape.SizeAllCursor)  # Move cursor
        
        super().mousePressEvent(event)
        
    def mouseMoveEvent(self, event):
        """Handle mouse move events for text dragging and resizing"""
        if self.resizing_text and self.drag_start_pos:
            # Calculate size change
            delta = event.pos() - self.drag_start_pos
            old_rect = QRect(self.text_rect)
            
            # Handle resizing from different corners
            if self.resize_corner == 'top_left':
                new_width = max(self.min_text_width, old_rect.width() - delta.x())
                new_height = max(self.min_text_height, old_rect.height() - delta.y())
                new_x = old_rect.right() - new_width
                new_y = old_rect.bottom() - new_height
                self.text_rect.setRect(new_x, new_y, new_width, new_height)
            elif self.resize_corner == 'top_right':
                new_width = max(self.min_text_width, old_rect.width() + delta.x())
                new_height = max(self.min_text_height, old_rect.height() - delta.y())
                new_y = old_rect.bottom() - new_height
                self.text_rect.setRect(old_rect.x(), new_y, new_width, new_height)
            elif self.resize_corner == 'bottom_left':
                new_width = max(self.min_text_width, old_rect.width() - delta.x())
                new_height = max(self.min_text_height, old_rect.height() + delta.y())
                new_x = old_rect.right() - new_width
                self.text_rect.setRect(new_x, old_rect.y(), new_width, new_height)
            elif self.resize_corner == 'bottom_right':
                new_width = max(self.min_text_width, old_rect.width() + delta.x())
                new_height = max(self.min_text_height, old_rect.height() + delta.y())
                self.text_rect.setSize(QSize(new_width, new_height))
            
            # Update drag start position for continuous resizing
            self.drag_start_pos = event.pos()
            self.constrain_text_area_to_bounds()
            # Force repaint to update font size during resize
            print(f"DEBUG: Resizing text area to {self.text_rect.width()}x{self.text_rect.height()}")
            # Force immediate repaint to recalculate font size
            self.repaint()
                
        elif self.dragging_text and self.drag_start_pos:
            # Calculate new position
            new_pos = event.pos() - self.drag_start_pos
            
            # Constrain to frame bounds
            frame_rect = self.rect()
            
            # Ensure text area stays within frame and below the image
            min_x = 10
            max_x = frame_rect.width() - self.text_rect.width() - 10
            min_y = 310  # Below the image (300px + 10px margin)
            max_y = frame_rect.height() - self.text_rect.height() - 10
            
            new_x = max(min_x, min(max_x, new_pos.x()))
            new_y = max(min_y, min(max_y, new_pos.y()))
            
            self.text_rect.moveTopLeft(QPoint(new_x, new_y))
            self.update()
                
        super().mouseMoveEvent(event)
        
    def mouseReleaseEvent(self, event):
        """Handle mouse release events"""
        if self.resizing_text:
            self.resizing_text = False
            self.resize_corner = None
            self.setCursor(Qt.CursorShape.ArrowCursor)
            # Force a repaint to recalculate font size with new dimensions
            print(f"DEBUG: Resize finished, final size: {self.text_rect.width()}x{self.text_rect.height()}")
            # Force immediate repaint to recalculate font size
            self.repaint()
        elif self.dragging_text:
            self.dragging_text = False
            self.setCursor(Qt.CursorShape.ArrowCursor)
        super().mouseReleaseEvent(event)

class PreviewWidget(QWidget):
    """Widget for displaying a preview of the video configuration"""
    
    def __init__(self):
        super().__init__()
        self.groups_data = []
        self.active_group_index = -1
        self.setup_ui()
        
    def setup_ui(self):
        """Setup the user interface"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(5, 5, 5, 5)
        layout.setSpacing(5)
        
        # Preview area with PERFECT TikTok aspect ratio (9:16)
        self.preview_frame = PreviewFrame()  # Use custom preview frame
        self.preview_frame.setStyleSheet("""
            QFrame {
                border: 2px solid #ddd;
                border-radius: 8px;
                background-color: white;
            }
        """)
        
        # Set size policy to maintain fixed aspect ratio
        self.preview_frame.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        
        preview_layout = QVBoxLayout(self.preview_frame)
        preview_layout.setContentsMargins(0, 0, 0, 0)  # Remove margins for full width
        preview_layout.setSpacing(0)  # Remove spacing
        
        # Image preview area - TOP HALF (full width, no padding)
        self.image_preview_label = QLabel("Preview Image #1 here")
        self.image_preview_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.image_preview_label.setStyleSheet("""
            QLabel {
                border: none;
                background-color: #f0f0f0;
                color: #666;
                font-weight: bold;
                padding: 0px;
                margin: 0px;
            }
        """)
        
        # Set size policy for image label to take full width and exactly 400px height
        self.image_preview_label.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.image_preview_label.setFixedHeight(400)  # Exactly 400px height for square image
        self.image_preview_label.setFixedWidth(400)  # Force exact width to match frame
        preview_layout.addWidget(self.image_preview_label)
        
        # Add stretch to push content to the top
        preview_layout.addStretch()
        
        layout.addWidget(self.preview_frame)
        
        # Info label
        self.info_label = QLabel("Preview: No group selected")
        self.info_label.setStyleSheet("""
            QLabel {
                color: #666;
                font-size: 11px;
                padding: 5px;
                background-color: #f5f5f5;
                border-radius: 3px;
            }
        """)
        layout.addWidget(self.info_label)
        
        # Set fixed size for the preview frame to maintain PERFECT 9:16 aspect ratio
        # 9:16 ratio = 0.5625, so if width is 400, height should be 400/0.5625 = 711
        preview_width = 400
        preview_height = int(preview_width * (1920/1080))  # 711px for 9:16 ratio
        self.preview_frame.setFixedSize(preview_width, preview_height)
        
        # Ensure the preview widget itself maintains proper sizing
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        self.setMinimumHeight(750)  # Preview frame (711) + info label + margins
        
    def update_preview(self, groups_data, active_group_index):
        """Update the preview with new groups data"""
        self.groups_data = groups_data
        self.active_group_index = active_group_index
        
        # Pass data to the custom preview frame
        self.preview_frame.set_data(groups_data, active_group_index)
        
        if active_group_index >= 0 and active_group_index < len(groups_data):
            self.update_active_group_preview(active_group_index)
        else:
            self.clear_preview()
            
    def update_active_group_preview(self, group_index):
        """Update the preview for the active group"""
        if 0 <= group_index < len(self.groups_data):
            group_data = self.groups_data[group_index]
            self.active_group_index = group_index
            
            # Update image preview
            if group_data.get('images'):
                first_image = group_data['images'][0]
                self.show_image_preview(first_image)
            else:
                self.image_preview_label.clear()
                self.image_preview_label.setText("No images")
            
            # Update info label
            image_count = len(group_data.get('images', []))
            self.info_label.setText(f"Preview: Group {group_index + 1}, {image_count} image(s)")
        else:
            self.clear_preview()
            
    def show_image_preview(self, image_path):
        """Show image in preview"""
        if os.path.exists(image_path):
            pixmap = QPixmap(image_path)
            if not pixmap.isNull():
                # Force the image to use the full frame width (400px)
                # This ensures the image fills the entire preview area
                frame_width = 400  # Fixed width to match the preview frame
                
                # Make the image fill the full width of the preview frame
                # Scale to exactly 400px width, maintaining square aspect ratio
                scaled_pixmap = pixmap.scaled(
                    frame_width, frame_width,  # Use full frame width, square aspect ratio
                    Qt.AspectRatioMode.KeepAspectRatio,  # Maintain aspect ratio
                    Qt.TransformationMode.SmoothTransformation
                )
                
                self.image_preview_label.setPixmap(scaled_pixmap)
                self.image_preview_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
                
                # Update the current image height in the preview frame
                # Use square image proportions: 400px for image (same as width), matching video output
                self.preview_frame.current_image_height = 400  # Square image height
                print(f"DEBUG: Image preview - Original: {pixmap.width()}x{pixmap.height()}, Scaled: {scaled_pixmap.width()}x{scaled_pixmap.height()}, Frame width: {frame_width}, Image height: {self.preview_frame.current_image_height}")
                
                # Update text area positioning based on new image height
                if self.preview_frame.active_group_index >= 0:
                    self.preview_frame.maximize_text_area()
            else:
                self.image_preview_label.setText("Error loading image")
        else:
            self.image_preview_label.setText("Image not found")
            
    def clear_preview(self):
        """Clear the preview display"""
        self.image_preview_label.clear()
        self.image_preview_label.setText("No image selected")
        self.image_preview_label.setStyleSheet("""
            QLabel {
                border: none;
                background-color: #f0f0f0;
                color: #999;
                font-weight: bold;
            }
        """)
        
        self.info_label.setText("Preview: No group selected")
        
    def resizeEvent(self, event):
        """Handle resize events"""
        super().resizeEvent(event)
        # Keep the preview frame at fixed size with 9:16 aspect ratio
        preview_width = 400
        preview_height = int(preview_width * (1920/1080))  # 711px for 9:16 ratio
        self.preview_frame.setFixedSize(preview_width, preview_height)
