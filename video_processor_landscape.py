"""
Landscape Format Video Processor (YouTube 16:9)
Square image on the left, captions on the right — inherits portrait slide/export logic.
"""

import os
import tempfile
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from video_processor_portrait import PortraitVideoProcessor

try:
    from mutagen.mp3 import MP3
    from mutagen.wave import WAVE
    MUTAGEN_AVAILABLE = True
except ImportError:
    MUTAGEN_AVAILABLE = False


class LandscapeVideoProcessor(PortraitVideoProcessor):
    """YouTube 16:9 — reuses portrait per-slide captions, crops, and word highlighting."""

    def __init__(self):
        super().__init__()
        print("DEBUG: Landscape video processor initialized (inherits portrait export)")

    def _layout_slide_frame(self, img, crop, width, height):
        """Square image on the left; right panel reserved for caption boxes."""
        image_size = height
        square = self._crop_fill_image(img, crop, image_size, image_size)
        frame = np.zeros((height, width, 3), dtype=np.uint8)
        frame[0:image_size, 0:image_size] = square
        return frame

    def _default_text_boxes_for_slides(self) -> list[dict]:
        from slide_text_layout import default_text_boxes_for_format
        return default_text_boxes_for_format("YouTube Landscape (16:9)")

    def create_opening_screen(self, first_image_path, opening_text, duration, width, height, fps, out, font_name='Arial', font_size=80, line_spacing=1.2, group_audio_path=None):
        """Create opening screen with spinning and zooming effect using the first image"""
        print(f"DEBUG: Creating opening screen with first image: '{first_image_path}'")
        print(f"DEBUG: Opening text: '{opening_text}'")
        print(f"DEBUG: Font settings - Name: {font_name}, Size: {font_size}, Spacing: {line_spacing}")
        
        # Calculate total duration: whoosh.mp3 + group audio
        whoosh_duration = 0.5  # Default whoosh duration
        group_audio_duration = duration
        
        # Get whoosh duration
        whoosh_path = "whoosh.mp3"
        if os.path.exists(whoosh_path) and MUTAGEN_AVAILABLE:
            try:
                if whoosh_path.lower().endswith('.mp3'):
                    audio = MP3(whoosh_path)
                    whoosh_duration = audio.info.length
                else:
                    audio = WAVE(whoosh_path)
                    whoosh_duration = audio.info.length
                print(f"DEBUG: Whoosh duration: {whoosh_duration:.2f}s")
            except:
                whoosh_duration = 0.5
        
        # Get group audio duration
        if group_audio_path and os.path.exists(group_audio_path):
            if MUTAGEN_AVAILABLE:
                try:
                    audio = WAVE(group_audio_path)
                    group_audio_duration = audio.info.length
                    print(f"DEBUG: Group audio duration: {group_audio_duration:.2f}s")
                except:
                    group_audio_duration = duration
            else:
                group_audio_duration = duration
        else:
            print(f"DEBUG: No group audio provided, using default duration: {duration}s")
        
        # Calculate total duration
        actual_duration = whoosh_duration + group_audio_duration
        print(f"DEBUG: Opening screen total duration: {actual_duration:.2f}s (whoosh: {whoosh_duration:.2f}s + group: {group_audio_duration:.2f}s)")
        
        # Load the first image
        if not first_image_path or not os.path.exists(first_image_path):
            print(f"DEBUG: First image not found: {first_image_path}, creating fallback opening screen")
            # Create fallback opening screen
            frame = np.zeros((height, width, 3), dtype=np.uint8)
            # Create blue rectangle on the left side
            image_size = height  # Square image on left
            rect_width = image_size
            rect_height = image_size
            rect_x = 0
            blue_color = (139, 69, 19)  # Dark blue (BGR format)
            frame[0:rect_height, 0:rect_width] = blue_color
            
            # Add white border
            border_thickness = 5
            white_color = (255, 255, 255)
            frame[0:border_thickness, 0:rect_width] = white_color
            frame[rect_height-border_thickness:rect_height, 0:rect_width] = white_color
            frame[0:rect_height, 0:border_thickness] = white_color
            frame[0:rect_height, rect_width-border_thickness:rect_width] = white_color
            
            # Convert to PIL for text overlay
            pil_img = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
            draw = ImageDraw.Draw(pil_img)
            
            # Scale font size to match preview appearance in video
            preview_width = 400
            text_area_width = width - height  # Text area width (1920 - 1080 = 840px)
            base_scale_factor = text_area_width / preview_width  # Scale based on text area width
            landscape_boost = 1.5  # Increase font size by 50% for landscape
            scale_factor = base_scale_factor * landscape_boost
            scaled_font_size = int(font_size * scale_factor)
            
            print(f"DEBUG: Opening screen fallback - Using scaled font size: {scaled_font_size} (from {font_size}, text area width: {text_area_width}, base scale: {base_scale_factor:.2f}, landscape boost: {landscape_boost}, final scale: {scale_factor:.2f})")
            
            # Load font with scaled size
            font = None
            
            # Map common font names to their actual file names
            font_mapping = {
                'Comic Sans MS': ['comic.ttf', 'comicbd.ttf', 'comici.ttf', 'comicz.ttf'],
                'Arial': ['arial.ttf', 'arial.ttc', 'ARIAL.TTF', 'ARIAL.TTC'],
                'Times New Roman': ['times.ttf', 'timesbd.ttf', 'timesi.ttf', 'timesbi.ttf'],
                'Verdana': ['verdana.ttf', 'verdanab.ttf', 'verdanai.ttf', 'verdanaz.ttf'],
                'Tahoma': ['tahoma.ttf', 'tahomabd.ttf'],
                'Georgia': ['georgia.ttf', 'georgiab.ttf', 'georgiai.ttf', 'georgiaz.ttf'],
                'Impact': ['impact.ttf', 'IMPACT.TTF'],
                'Courier New': ['cour.ttf', 'courbd.ttf', 'couri.ttf', 'courbi.ttf'],
                'Trebuchet MS': ['trebuc.ttf', 'trebucbd.ttf', 'trebucit.ttf', 'trebucbi.ttf'],
                'Lucida Console': ['lucon.ttf', 'LUCON.TTF'],
                'Microsoft Sans Serif': ['micross.ttf', 'MICROSS.TTF'],
                'Segoe UI': ['segoeui.ttf', 'segoeuib.ttf', 'segoeuii.ttf', 'segoeuiz.ttf']
            }
            
            # Get the list of possible font files for this font name
            font_files = font_mapping.get(font_name, [])
            
            # Also try the original font name with common extensions
            font_files.extend([
                f"{font_name}.ttf",
                f"{font_name}.TTF",
                f"{font_name.lower()}.ttf",
                f"{font_name.lower()}.TTF",
                f"{font_name.replace(' ', '')}.ttf",
                f"{font_name.replace(' ', '').lower()}.ttf"
            ])
            
            # Try to load the font
            for font_file in font_files:
                font_path = f"C:/Windows/Fonts/{font_file}"
                try:
                    if os.path.exists(font_path):
                        font = ImageFont.truetype(font_path, scaled_font_size)
                        print(f"DEBUG: Successfully loaded font '{font_name}' from {font_path}")
                        break
                except Exception as e:
                    print(f"DEBUG: Failed to load font '{font_name}' from {font_path}: {e}")
                    continue
            
            if font is None:
                print(f"DEBUG: Could not load font '{font_name}', using default font")
                font = ImageFont.load_default()
            
            # Calculate text position (center of the blue rectangle)
            bbox = draw.textbbox((0, 0), opening_text, font=font)
            text_width = bbox[2] - bbox[0]
            text_height = bbox[3] - bbox[1]
            
            # Position text in center of the blue rectangle
            text_x = (rect_width - text_width) // 2
            text_y = (rect_height - text_height) // 2
            
            # Draw text with white color and black outline for better visibility
            outline_color = (0, 0, 0)  # Black outline
            text_color = (255, 255, 255)  # White text
            
            # Draw outline
            for dx in [-2, -1, 0, 1, 2]:
                for dy in [-2, -1, 0, 1, 2]:
                    if dx != 0 or dy != 0:
                        draw.text((text_x + dx, text_y + dy), opening_text, fill=outline_color, font=font)
            
            # Draw main text
            draw.text((text_x, text_y), opening_text, fill=text_color, font=font)
            
            # Convert back to OpenCV format
            opening_img = cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)
        else:
            # Load and process the first image
            print(f"DEBUG: Loading first image for opening screen: {first_image_path}")
            img = cv2.imread(first_image_path)
            if img is None:
                print(f"DEBUG: Failed to load first image: {first_image_path}")
                return
            
            # Resize image to fit the left side (square)
            image_size = height  # Square image on left
            img_resized = cv2.resize(img, (image_size, image_size), interpolation=cv2.INTER_LANCZOS4)
        
        # Calculate frames for the opening sequence
        total_frames = int(actual_duration * fps)
        print(f"DEBUG: Opening screen - creating {total_frames} frames over {actual_duration:.2f}s")
        
        # Create spinning and zooming effect - ONLY for the image on left side
        print(f"DEBUG: Applying spinning and zooming effects to opening screen over {total_frames} frames")
        
        # Calculate whoosh frames
        whoosh_frames = int(whoosh_duration * fps)
        print(f"DEBUG: Whoosh duration: {whoosh_duration:.2f}s = {whoosh_frames} frames")
        
        # Load font once per group (not every frame) - MOVE OUTSIDE THE LOOP
        if not hasattr(self, 'font_cache'):
            self.font_cache = {}
        
        font_key = f"opening_{font_name}_{font_size}_{width}_{height}"
        if font_key not in self.font_cache:
            # Scale font size to match preview appearance in video
            preview_width = 400
            text_area_width = width - height  # Text area width (1920 - 1080 = 840px)
            scale_factor = text_area_width / preview_width  # Scale based on text area width
            scaled_font_size = int(font_size * scale_factor)
            
            print(f"DEBUG: Opening screen - Loading font ONCE per group: {scaled_font_size} (from {font_size}, text area width: {text_area_width})")
            
            # Load font with scaled size
            font = None
            
            # Map common font names to their actual file names
            font_mapping = {
                'Comic Sans MS': ['comic.ttf', 'comicbd.ttf', 'comici.ttf', 'comicz.ttf'],
                'Arial': ['arial.ttf', 'arial.ttc', 'ARIAL.TTF', 'ARIAL.TTC'],
                'Times New Roman': ['times.ttf', 'timesbd.ttf', 'timesi.ttf', 'timesbi.ttf'],
                'Verdana': ['verdana.ttf', 'verdanab.ttf', 'verdanai.ttf', 'verdanaz.ttf'],
                'Tahoma': ['tahoma.ttf', 'tahomabd.ttf'],
                'Georgia': ['georgia.ttf', 'georgiab.ttf', 'georgiai.ttf', 'georgiaz.ttf'],
                'Impact': ['impact.ttf', 'IMPACT.TTF'],
                'Courier New': ['cour.ttf', 'courbd.ttf', 'couri.ttf', 'courbi.ttf'],
                'Trebuchet MS': ['trebuc.ttf', 'trebucbd.ttf', 'trebucit.ttf', 'trebucbi.ttf'],
                'Lucida Console': ['lucon.ttf', 'LUCON.TTF'],
                'Microsoft Sans Serif': ['micross.ttf', 'MICROSS.TTF'],
                'Segoe UI': ['segoeui.ttf', 'segoeuib.ttf', 'segoeuii.ttf', 'segoeuiz.ttf']
            }
            
            # Get the list of possible font files for this font name
            font_files = font_mapping.get(font_name, [])
            
            # Also try the original font name with common extensions
            font_files.extend([
                f"{font_name}.ttf",
                f"{font_name}.TTF",
                f"{font_name.lower()}.ttf",
                f"{font_name.lower()}.TTF",
                f"{font_name.replace(' ', '')}.ttf",
                f"{font_name.replace(' ', '').lower()}.ttf"
            ])
            
            # Try to load the font
            for font_file in font_files:
                font_path = f"C:/Windows/Fonts/{font_file}"
                try:
                    if os.path.exists(font_path):
                        font = ImageFont.truetype(font_path, scaled_font_size)
                        print(f"DEBUG: Successfully loaded font '{font_name}' from {font_path}")
                        break
                except Exception as e:
                    print(f"DEBUG: Failed to load font '{font_name}' from {font_path}: {e}")
                    continue
            
            if font is None:
                print(f"DEBUG: Could not load font '{font_name}', using default font")
                font = ImageFont.load_default()
            
            # Cache the font
            self.font_cache[font_key] = font
        
        # Use cached font
        cached_font = self.font_cache[font_key]
        
        for frame_idx in range(total_frames):
            # Split into two phases: spinning (during whoosh) and static (during voice)
            if frame_idx < whoosh_frames:
                # Spinning phase - during whoosh.mp3
                whoosh_frame_progress = frame_idx / whoosh_frames
                angle = whoosh_frame_progress * 1080  # 3 full rotations (1080 degrees) during whoosh
                scale = 0.5 + 0.5 * whoosh_frame_progress  # Start at 50%, zoom to 100%
                
                if frame_idx % 90 == 0:  # Every 3 seconds (30 fps)
                    print(f"DEBUG: Spinning Frame {frame_idx}/{whoosh_frames} - Angle: {angle:.1f}°, Scale: {scale:.2f}x")
            else:
                # Static phase - during voice
                angle = 0  # No rotation
                scale = 1.0  # Full size
                
                if frame_idx == whoosh_frames:
                    print(f"DEBUG: Starting static phase at frame {whoosh_frames}")
            
            if frame_idx % 90 == 0:  # Every 3 seconds (30 fps)
                print(f"DEBUG: Frame {frame_idx}/{total_frames} - Angle: {angle:.1f}°, Scale: {scale:.2f}x")
            
            # Create the base frame with static text on right side
            base_frame = np.zeros((height, width, 3), dtype=np.uint8)
            
            # Apply transformation ONLY to the image on the left side
            image_center = (image_size // 2, image_size // 2)
            rotation_matrix = cv2.getRotationMatrix2D(image_center, angle, scale)
            
            # Transform only the image
            transformed_image = cv2.warpAffine(img_resized, rotation_matrix, (image_size, image_size))
            
            # Place the transformed image on the left side
            base_frame[0:image_size, 0:image_size] = transformed_image
            
            # Add the static text to the right side (no transformation)
            pil_frame = Image.fromarray(cv2.cvtColor(base_frame, cv2.COLOR_BGR2RGB))
            draw = ImageDraw.Draw(pil_frame)
            
            # Use cached font from outside the loop
            font = cached_font
            
            # Calculate text area (right side of video)
            text_area_x = image_size  # Start text area after the square image
            text_area_y = 0
            text_area_height = height
            text_area_width = width - image_size
            
            # Get scaled font size from the cached font
            scaled_font_size = int(font_size * (text_area_width / 400))  # Scale based on text area width
            
            # Split text into lines for better display
            lines = opening_text.split('\n')
            if not lines:
                lines = [opening_text]
            
            # Calculate line height using the scaled font size
            line_height = int(scaled_font_size * line_spacing)
            
            # Calculate total text height including word wrapping
            max_line_width = text_area_width - 100  # 50px margin on each side
            total_wrapped_lines = 0
            for line in lines:
                if line.strip():
                    wrapped_lines = self._wrap_text(draw, line, font, max_line_width)
                    total_wrapped_lines += len(wrapped_lines)
                else:
                    total_wrapped_lines += 1  # Empty lines still take space
            
            total_text_height = total_wrapped_lines * line_height
            
            # Position text to better fill the text area
            available_text_height = height - 40  # 20px margin top and bottom
            
            # Position text to use more of the available space
            if total_text_height < available_text_height:
                # If text is shorter, position it in center of text area
                text_start_y = 20 + (available_text_height - total_text_height) // 2
            else:
                # If text is longer, start at top with margin
                text_start_y = 20  # 20px margin from top of text area
            
            # Ensure text doesn't go below the video bounds
            if text_start_y + total_text_height > height - 20:  # 20px margin from bottom
                text_start_y = height - total_text_height - 20
            
            # Draw each line of text with proper positioning
            current_y = text_start_y
            
            for line_idx, line in enumerate(lines):
                if line.strip():  # Only draw non-empty lines
                    # Word wrap the line if it's too long for the text area width
                    wrapped_lines = self._wrap_text(draw, line, font, max_line_width)
                    
                    # Draw each wrapped line
                    for wrap_idx, wrapped_line in enumerate(wrapped_lines):
                        # Get text bounding box to center it horizontally in text area
                        bbox = draw.textbbox((0, 0), wrapped_line, font=font)
                        text_width = bbox[2] - bbox[0]
                        text_x = text_area_x + (text_area_width - text_width) // 2
                        
                        # Draw text with white color and black outline for better visibility
                        outline_color = (0, 0, 0)  # Black outline
                        text_color = (255, 255, 255)  # White text
                        
                        # Draw outline (slightly larger)
                        for dx in [-2, -1, 0, 1, 2]:
                            for dy in [-2, -1, 0, 1, 2]:
                                if dx != 0 or dy != 0:
                                    draw.text((text_x + dx, current_y + dy), wrapped_line, fill=outline_color, font=font)
                        
                        # Draw main text
                        draw.text((text_x, current_y), wrapped_line, fill=text_color, font=font)
                        
                        # Move to next line
                        current_y += line_height
                else:
                    # Empty line - just add spacing
                    current_y += line_height
            
            # Convert back to OpenCV format
            final_frame = cv2.cvtColor(np.array(pil_frame), cv2.COLOR_RGB2BGR)
            
            # Add fade in effect for first 20% of frames
            frame_progress = frame_idx / total_frames
            if frame_progress < 0.2:
                fade_alpha = frame_progress / 0.2
                # Create a black background for fade effect
                black_bg = np.zeros((height, width, 3), dtype=np.uint8)
                final_frame = cv2.addWeighted(black_bg, 1 - fade_alpha, final_frame, fade_alpha, 0)
            
            # Add fade out effect for last 20% of frames
            elif frame_progress > 0.8:
                fade_alpha = (1 - frame_progress) / 0.2
                # Create a black background for fade effect
                black_bg = np.zeros((height, width, 3), dtype=np.uint8)
                final_frame = cv2.addWeighted(black_bg, 1 - fade_alpha, final_frame, fade_alpha, 0)
            
            # Write frame
            out.write(final_frame)
        
        # Add whoosh.mp3 and the group's audio to the list for later processing
        if not hasattr(self, 'audio_files'):
            self.audio_files = []
        
        # Add whoosh.mp3 at the beginning
        whoosh_path = "whoosh.mp3"
        if os.path.exists(whoosh_path):
            # Get whoosh duration
            whoosh_duration = 0.5  # Default duration
            if MUTAGEN_AVAILABLE:
                try:
                    if whoosh_path.lower().endswith('.mp3'):
                        audio = MP3(whoosh_path)
                        whoosh_duration = audio.info.length
                    else:
                        audio = WAVE(whoosh_path)
                        whoosh_duration = audio.info.length
                    print(f"DEBUG: Whoosh duration: {whoosh_duration:.2f}s")
                except:
                    whoosh_duration = 0.5
            self.audio_files.insert(0, (whoosh_path, whoosh_duration))
            print(f"DEBUG: Added whoosh.mp3 to opening screen audio")
        else:
            print(f"DEBUG: Warning: whoosh.mp3 not found at {whoosh_path}")
        
        # Add the group's audio
        if group_audio_path and os.path.exists(group_audio_path):
            self.audio_files.append((group_audio_path, actual_duration))
            print(f"DEBUG: Added group audio to opening screen: {group_audio_path}")
        else:
            print(f"DEBUG: No group audio to add for opening screen")
        
        print(f"DEBUG: Opening screen created with {total_frames} frames")

    def create_closing_screen(self, last_image_path, closing_text, duration, width, height, fps, out, font_name='Arial', font_size=80, line_spacing=1.2, group_audio_path=None):
        """Create closing screen with spinning and zooming effect using the last image"""
        print(f"DEBUG: Creating closing screen with last image: '{last_image_path}'")
        print(f"DEBUG: Closing text: '{closing_text}'")
        print(f"DEBUG: Font settings - Name: {font_name}, Size: {font_size}, Spacing: {line_spacing}")
        
        # Calculate total duration: whoosh.mp3 + group audio
        whoosh_duration = 0.5  # Default whoosh duration
        group_audio_duration = duration
        
        # Get whoosh duration
        whoosh_path = "whoosh.mp3"
        if os.path.exists(whoosh_path) and MUTAGEN_AVAILABLE:
            try:
                if whoosh_path.lower().endswith('.mp3'):
                    audio = MP3(whoosh_path)
                    whoosh_duration = audio.info.length
                else:
                    audio = WAVE(whoosh_path)
                    whoosh_duration = audio.info.length
                print(f"DEBUG: Whoosh duration: {whoosh_duration:.2f}s")
            except:
                whoosh_duration = 0.5
        
        # Get group audio duration
        if group_audio_path and os.path.exists(group_audio_path):
            if MUTAGEN_AVAILABLE:
                try:
                    audio = WAVE(group_audio_path)
                    group_audio_duration = audio.info.length
                    print(f"DEBUG: Group audio duration: {group_audio_duration:.2f}s")
                except:
                    group_audio_duration = duration
            else:
                group_audio_duration = duration
        else:
            print(f"DEBUG: No group audio provided, using default duration: {duration}s")
        
        # Calculate total duration
        actual_duration = whoosh_duration + group_audio_duration
        print(f"DEBUG: Closing screen total duration: {actual_duration:.2f}s (whoosh: {whoosh_duration:.2f}s + group: {group_audio_duration:.2f}s)")
        
        # Load the last image
        if not last_image_path or not os.path.exists(last_image_path):
            print(f"DEBUG: Last image not found: {last_image_path}, creating fallback closing screen")
            # Create fallback closing screen
            frame = np.zeros((height, width, 3), dtype=np.uint8)
            # Create blue rectangle on the left side
            image_size = height  # Square image on left
            rect_width = image_size
            rect_height = image_size
            rect_x = 0
            blue_color = (139, 69, 19)  # Dark blue (BGR format)
            frame[0:rect_height, 0:rect_width] = blue_color
            
            # Add white border
            border_thickness = 5
            white_color = (255, 255, 255)
            frame[0:border_thickness, 0:rect_width] = white_color
            frame[rect_height-border_thickness:rect_height, 0:rect_width] = white_color
            frame[0:rect_height, 0:border_thickness] = white_color
            frame[0:rect_height, rect_width-border_thickness:rect_width] = white_color
            
            # Convert to PIL for text overlay
            pil_img = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
            draw = ImageDraw.Draw(pil_img)
            
            # Try to load font with specified settings
            try:
                font = ImageFont.truetype(f"{font_name.lower()}.ttf", font_size)
            except:
                try:
                    font = ImageFont.truetype("arial.ttf", font_size)
                except:
                    font = ImageFont.load_default()
            
            # Calculate text position (center of the blue rectangle)
            bbox = draw.textbbox((0, 0), closing_text, font=font)
            text_width = bbox[2] - bbox[0]
            text_height = bbox[3] - bbox[1]
            
            # Position text in center of the blue rectangle
            text_x = (rect_width - text_width) // 2
            text_y = (rect_height - text_height) // 2
            
            # Draw text with white color and black outline for better visibility
            outline_color = (0, 0, 0)  # Black outline
            text_color = (255, 255, 255)  # White text
            
            # Draw outline
            for dx in [-2, -1, 0, 1, 2]:
                for dy in [-2, -1, 0, 1, 2]:
                    if dx != 0 or dy != 0:
                        draw.text((text_x + dx, text_y + dy), closing_text, fill=outline_color, font=font)
            
            # Draw main text
            draw.text((text_x, text_y), closing_text, fill=text_color, font=font)
            
            # Convert back to OpenCV format
            closing_img = cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)
        else:
            # Load and process the last image
            print(f"DEBUG: Loading last image for closing screen: {last_image_path}")
            img = cv2.imread(last_image_path)
            if img is None:
                print(f"DEBUG: Failed to load last image: {last_image_path}")
                return
            
            # Resize image to fit the left side (square)
            image_size = height  # Square image on left
            img_resized = cv2.resize(img, (image_size, image_size), interpolation=cv2.INTER_LANCZOS4)
        
        # Calculate frames for the closing sequence
        total_frames = int(actual_duration * fps)
        print(f"DEBUG: Closing screen will be {actual_duration:.2f}s long (based on recorded audio), creating {total_frames} frames")
        
        # Create reverse spinning and zooming effect - ONLY for the image on left side
        print(f"DEBUG: Applying reverse spinning and zooming effects to closing screen over {total_frames} frames")
        
        # Calculate whoosh frames
        whoosh_frames = int(whoosh_duration * fps)
        print(f"DEBUG: Whoosh duration: {whoosh_duration:.2f}s = {whoosh_frames} frames")
        
        # Load font once per group (not every frame) - MOVE OUTSIDE THE LOOP
        if not hasattr(self, 'font_cache'):
            self.font_cache = {}
        
        font_key = f"{font_name}_{font_size}_{width}_{height}"
        if font_key not in self.font_cache:
            # Scale font size to match preview appearance in video
            preview_width = 400
            text_area_width = width - height  # Text area width (1920 - 1080 = 840px)
            scale_factor = text_area_width / preview_width  # Scale based on text area width
            scaled_font_size = int(font_size * scale_factor)
            
            print(f"DEBUG: Closing screen - Loading font once per group: {scaled_font_size} (from {font_size}, text area width: {text_area_width})")
            
            # Load font with scaled size
            font = None
            
            # Map common font names to their actual file names
            font_mapping = {
                'Comic Sans MS': ['comic.ttf', 'comicbd.ttf', 'comici.ttf', 'comicz.ttf'],
                'Arial': ['arial.ttf', 'arial.ttc', 'ARIAL.TTF', 'ARIAL.TTC'],
                'Times New Roman': ['times.ttf', 'timesbd.ttf', 'timesi.ttf', 'timesbi.ttf'],
                'Verdana': ['verdana.ttf', 'verdanab.ttf', 'verdanai.ttf', 'verdanaz.ttf'],
                'Tahoma': ['tahoma.ttf', 'tahomabd.ttf'],
                'Georgia': ['georgia.ttf', 'georgiab.ttf', 'georgiai.ttf', 'georgiaz.ttf'],
                'Impact': ['impact.ttf', 'IMPACT.TTF'],
                'Courier New': ['cour.ttf', 'courbd.ttf', 'couri.ttf', 'courbi.ttf'],
                'Trebuchet MS': ['trebuc.ttf', 'trebucbd.ttf', 'trebucit.ttf', 'trebucbi.ttf'],
                'Lucida Console': ['lucon.ttf', 'LUCON.TTF'],
                'Microsoft Sans Serif': ['micross.ttf', 'MICROSS.TTF'],
                'Segoe UI': ['segoeui.ttf', 'segoeuib.ttf', 'segoeuii.ttf', 'segoeuiz.ttf']
            }
            
            # Get the list of possible font files for this font name
            font_files = font_mapping.get(font_name, [])
            
            # Also try the original font name with common extensions
            font_files.extend([
                f"{font_name}.ttf",
                f"{font_name}.TTF",
                f"{font_name.lower()}.ttf",
                f"{font_name.lower()}.TTF",
                f"{font_name.replace(' ', '')}.ttf",
                f"{font_name.replace(' ', '').lower()}.ttf"
            ])
            
            # Try to load the font
            for font_file in font_files:
                font_path = f"C:/Windows/Fonts/{font_file}"
                try:
                    if os.path.exists(font_path):
                        font = ImageFont.truetype(font_path, scaled_font_size)
                        print(f"DEBUG: Successfully loaded font '{font_name}' from {font_path}")
                        break
                except Exception as e:
                    print(f"DEBUG: Failed to load font '{font_name}' from {font_path}: {e}")
                    continue
            
            if font is None:
                print(f"DEBUG: Could not load font '{font_name}', using default font")
                font = ImageFont.load_default()
            
            # Cache the font
            self.font_cache[font_key] = font
        
        # Use cached font
        cached_font = self.font_cache[font_key]
        
        for frame_idx in range(total_frames):
            # Split into two phases: spinning (during whoosh) and static (during voice)
            if frame_idx < whoosh_frames:
                # Spinning phase - during whoosh.mp3
                whoosh_frame_progress = frame_idx / whoosh_frames
                angle = whoosh_frame_progress * 1080  # 3 full rotations (1080 degrees) during whoosh
                scale = 0.5 + 0.5 * whoosh_frame_progress  # Start at 50%, zoom to 100%
                
                if frame_idx % 90 == 0:  # Every 3 seconds (30 fps)
                    print(f"DEBUG: Closing Spinning Frame {frame_idx}/{whoosh_frames} - Angle: {angle:.1f}°, Scale: {scale:.2f}x")
            else:
                # Static phase - during voice
                angle = 0  # No rotation
                scale = 1.0  # Full size
                
                if frame_idx == whoosh_frames:
                    print(f"DEBUG: Closing screen - Starting static phase at frame {whoosh_frames}")
            
            if frame_idx % 90 == 0:  # Every 3 seconds (30 fps)
                print(f"DEBUG: Closing Frame {frame_idx}/{total_frames} - Angle: {angle:.1f}°, Scale: {scale:.2f}x")
            
            # Create the base frame with static text on right side
            base_frame = np.zeros((height, width, 3), dtype=np.uint8)
            
            # Apply transformation ONLY to the image on the left side
            image_center = (image_size // 2, image_size // 2)
            rotation_matrix = cv2.getRotationMatrix2D(image_center, angle, scale)
            
            # Transform only the image
            transformed_image = cv2.warpAffine(img_resized, rotation_matrix, (image_size, image_size))
            
            # Place the transformed image on the left side
            base_frame[0:image_size, 0:image_size] = transformed_image
            
            # Add the static text to the right side (no transformation)
            pil_frame = Image.fromarray(cv2.cvtColor(base_frame, cv2.COLOR_BGR2RGB))
            draw = ImageDraw.Draw(pil_frame)
            
            # Use cached font from outside the loop
            font = cached_font
            
            # Calculate text area (right side of video)
            text_area_x = image_size  # Start text area after the square image
            text_area_y = 0
            text_area_height = height
            text_area_width = width - image_size
            
            # Get scaled font size from the cached font
            scaled_font_size = int(font_size * (text_area_width / 400))  # Scale based on text area width
            
            # Split text into lines for better display
            lines = closing_text.split('\n')
            if not lines:
                lines = [closing_text]
            
            # Calculate line height using the scaled font size
            line_height = int(scaled_font_size * line_spacing)
            
            # Calculate total text height including word wrapping
            max_line_width = text_area_width - 100  # 50px margin on each side
            total_wrapped_lines = 0
            for line in lines:
                if line.strip():
                    wrapped_lines = self._wrap_text(draw, line, font, max_line_width)
                    total_wrapped_lines += len(wrapped_lines)
                else:
                    total_wrapped_lines += 1  # Empty lines still take space
            
            total_text_height = total_wrapped_lines * line_height
            
            # Position text to better fill the text area
            available_text_height = height - 40  # 20px margin top and bottom
            
            # Position text to use more of the available space
            if total_text_height < available_text_height:
                # If text is shorter, position it in center of text area
                text_start_y = 20 + (available_text_height - total_text_height) // 2
            else:
                # If text is longer, start at top with margin
                text_start_y = 20  # 20px margin from top of text area
            
            # Ensure text doesn't go below the video bounds
            if text_start_y + total_text_height > height - 20:  # 20px margin from bottom
                text_start_y = height - total_text_height - 20
            
            # Draw each line of text with proper positioning
            current_y = text_start_y
            
            for line_idx, line in enumerate(lines):
                if line.strip():  # Only draw non-empty lines
                    # Word wrap the line if it's too long for the text area width
                    wrapped_lines = self._wrap_text(draw, line, font, max_line_width)
                    
                    # Draw each wrapped line
                    for wrap_idx, wrapped_line in enumerate(wrapped_lines):
                        # Get text bounding box to center it horizontally in text area
                        bbox = draw.textbbox((0, 0), wrapped_line, font=font)
                        text_width = bbox[2] - bbox[0]
                        text_x = text_area_x + (text_area_width - text_width) // 2
                        
                        # Draw text with white color and black outline for better visibility
                        outline_color = (0, 0, 0)  # Black outline
                        text_color = (255, 255, 255)  # White text
                        
                        # Draw outline (slightly larger)
                        for dx in [-2, -1, 0, 1, 2]:
                            for dy in [-2, -1, 0, 1, 2]:
                                if dx != 0 or dy != 0:
                                    draw.text((text_x + dx, current_y + dy), wrapped_line, fill=outline_color, font=font)
                        
                        # Draw main text
                        draw.text((text_x, current_y), wrapped_line, fill=text_color, font=font)
                        
                        # Move to next line
                        current_y += line_height
                else:
                    # Empty line - just add spacing
                    current_y += line_height
            
            # Convert back to OpenCV format
            final_frame = cv2.cvtColor(np.array(pil_frame), cv2.COLOR_RGB2BGR)
            
            # Add fade in effect for first 20% of frames
            frame_progress = frame_idx / total_frames
            if frame_progress < 0.2:
                fade_alpha = frame_progress / 0.2
                # Create a black background for fade effect
                black_bg = np.zeros((height, width, 3), dtype=np.uint8)
                final_frame = cv2.addWeighted(black_bg, 1 - fade_alpha, final_frame, fade_alpha, 0)
            
            # Add fade out effect for last 20% of frames
            elif frame_progress > 0.8:
                fade_alpha = (1 - frame_progress) / 0.2
                # Create a black background for fade effect
                black_bg = np.zeros((height, width, 3), dtype=np.uint8)
                final_frame = cv2.addWeighted(black_bg, 1 - fade_alpha, final_frame, fade_alpha, 0)
            
            # Write frame
            out.write(final_frame)
        
        # Add whoosh.mp3 and the group's audio to the list for later processing
        if not hasattr(self, 'audio_files'):
            self.audio_files = []
        
        # Add whoosh.mp3 before the group audio
        whoosh_path = "whoosh.mp3"
        if os.path.exists(whoosh_path):
            # Get whoosh duration
            whoosh_duration = 0.5  # Default duration
            if MUTAGEN_AVAILABLE:
                try:
                    if whoosh_path.lower().endswith('.mp3'):
                        audio = MP3(whoosh_path)
                        whoosh_duration = audio.info.length
                    else:
                        audio = WAVE(whoosh_path)
                        whoosh_duration = audio.info.length
                    print(f"DEBUG: Whoosh duration: {whoosh_duration:.2f}s")
                except:
                    whoosh_duration = 0.5
            self.audio_files.append((whoosh_path, whoosh_duration))
            print(f"DEBUG: Added whoosh.mp3 to closing screen audio")
        else:
            print(f"DEBUG: Warning: whoosh.mp3 not found at {whoosh_path}")
        
        # Add the group's audio
        if group_audio_path and os.path.exists(group_audio_path):
            self.audio_files.append((group_audio_path, actual_duration))
            print(f"DEBUG: Added group audio to closing screen: {group_audio_path}")
        else:
            print(f"DEBUG: No group audio to add for closing screen")
        
        print(f"DEBUG: Closing screen created with {total_frames} frames")

    def cleanup(self):
        """Clean up temporary files"""
        try:
            import shutil
            shutil.rmtree(self.temp_dir, ignore_errors=True)
        except:
            pass
