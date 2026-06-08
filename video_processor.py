"""
Video Processor for Desktop Video Uploader Application
"""

import os
import tempfile
import uuid
from datetime import datetime
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import wave
import math
import struct

# TTS is now handled by tts_engines.py with Azure TTS only

# Try to import audio libraries
try:
    from pydub import AudioSegment
    PYDUB_AVAILABLE = True
    print("DEBUG: pydub and AudioSegment imported successfully")
except ImportError:
    PYDUB_AVAILABLE = False
    print("DEBUG: pydub not available for MP3 to WAV conversion")

try:
    from mutagen.mp3 import MP3
    from mutagen.wave import WAVE
    MUTAGEN_AVAILABLE = True
    print("DEBUG: mutagen imported successfully")
except ImportError:
    MUTAGEN_AVAILABLE = False
    print("DEBUG: mutagen not available for audio duration reading")

# Try to import moviepy for audio processing
try:
    from moviepy import VideoFileClip, AudioFileClip, concatenate_audioclips
    MOVIEPY_AVAILABLE = True
    print("DEBUG: moviepy imported successfully")
except ImportError:
    MOVIEPY_AVAILABLE = False
    print("DEBUG: moviepy not available for audio processing")

class VideoProcessor:
    """Handles video generation and processing"""

    def __init__(self):
        self.temp_dir = tempfile.mkdtemp()
        print(f"DEBUG: Temporary directory created at: {self.temp_dir}")
        self.output_dir = "output"
        os.makedirs(self.output_dir, exist_ok=True)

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
            # Create blue rectangle at the top
            rect_height = int(height * 0.4)
            rect_width = width
            rect_y = 0
            blue_color = (139, 69, 19)  # Dark blue (BGR format)
            frame[rect_y:rect_y+rect_height, 0:rect_width] = blue_color
            
            # Add white border
            border_thickness = 5
            white_color = (255, 255, 255)
            frame[rect_y:rect_y+border_thickness, 0:rect_width] = white_color
            frame[rect_y+rect_height-border_thickness:rect_y+rect_height, 0:rect_width] = white_color
            frame[rect_y:rect_y+rect_height, 0:border_thickness] = white_color
            frame[rect_y:rect_y+rect_height, rect_width-border_thickness:rect_width] = white_color
            
            # Convert to PIL for text overlay
            pil_img = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
            draw = ImageDraw.Draw(pil_img)
            
            # Scale font size to match preview appearance in video (same as regular groups)
            preview_width = 400
            video_width = width  # This is 1080px
            scale_factor = video_width / preview_width  # 2.7x scaling
            scaled_font_size = int(font_size * scale_factor)
            
            print(f"DEBUG: Opening screen fallback - Using scaled font size: {scaled_font_size} (from {font_size})")
            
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
            
            # Calculate text position
            bbox = draw.textbbox((0, 0), opening_text, font=font)
            text_width = bbox[2] - bbox[0]
            text_height = bbox[3] - bbox[1]
            
            # Position text in center of the blue rectangle
            text_x = (width - text_width) // 2
            text_y = rect_y + (rect_height - text_height) // 2
            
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
            
            # Resize image to fit only the top half of the video (like other images)
            image_width = width  # 1080px
            image_height = width  # 1080px (square, top half)
            img_resized = cv2.resize(img, (image_width, image_height), interpolation=cv2.INTER_LANCZOS4)
        
        # Calculate frames for the opening sequence
        total_frames = int(actual_duration * fps)
        print(f"DEBUG: Opening screen - creating {total_frames} frames over {actual_duration:.2f}s")
        
        # Create spinning and zooming effect - ONLY for the image in top half
        print(f"DEBUG: Applying spinning and zooming effects to opening screen over {total_frames} frames")
        
        # Calculate whoosh frames
        whoosh_frames = int(whoosh_duration * fps)
        print(f"DEBUG: Whoosh duration: {whoosh_duration:.2f}s = {whoosh_frames} frames")
        
        # Load font once per group (not every frame) - MOVE OUTSIDE THE LOOP
        if not hasattr(self, 'font_cache'):
            self.font_cache = {}
        
        font_key = f"opening_{font_name}_{font_size}_{width}_{height}"
        if font_key not in self.font_cache:
            # Scale font size to match preview appearance in video (same as regular groups)
            preview_width = 400
            video_width = width  # This is 1080px
            scale_factor = video_width / preview_width  # 2.7x scaling
            scaled_font_size = int(font_size * scale_factor)
            
            print(f"DEBUG: Opening screen - Loading font ONCE per group: {scaled_font_size} (from {font_size})")
            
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
            
            # Create the base frame with static text in bottom half
            base_frame = np.zeros((height, width, 3), dtype=np.uint8)
            
            # Apply transformation ONLY to the image in the top half
            image_center = (image_width // 2, image_height // 2)
            rotation_matrix = cv2.getRotationMatrix2D(image_center, angle, scale)
            
            # Transform only the image
            transformed_image = cv2.warpAffine(img_resized, rotation_matrix, (image_width, image_height))
            
            # Place the transformed image in the top half
            base_frame[0:image_height, 0:image_width] = transformed_image
            
            # Add the static text to the bottom half (no transformation)
            pil_frame = Image.fromarray(cv2.cvtColor(base_frame, cv2.COLOR_BGR2RGB))
            draw = ImageDraw.Draw(pil_frame)
            
            # Use cached font from outside the loop
            font = cached_font
            
            # Get scaled font size from the cached font
            scaled_font_size = int(font_size * (width / 400))  # Same scaling as above
            
            # Calculate text area (bottom half of video)
            text_area_y = image_height  # Start text area below the image
            text_area_height = height - text_area_y
            
            # Split text into lines for better display
            lines = opening_text.split('\n')
            if not lines:
                lines = [opening_text]
            
            # Calculate line height using the scaled font size
            line_height = int(scaled_font_size * line_spacing)
            
            # Calculate total text height including word wrapping
            max_line_width = width - 100  # 50px margin on each side
            total_wrapped_lines = 0
            for line in lines:
                if line.strip():
                    wrapped_lines = self._wrap_text(draw, line, font, max_line_width)
                    total_wrapped_lines += len(wrapped_lines)
                else:
                    total_wrapped_lines += 1  # Empty lines still take space
            
            total_text_height = total_wrapped_lines * line_height
            
            # Position text to better fill the text area
            available_text_height = height - text_area_y - 40  # 20px margin top and bottom
            
            # Position text to use more of the available space - start lower
            if total_text_height < available_text_height:
                # If text is shorter, position it lower in the text area (2/3 down)
                text_start_y = text_area_y + 20 + (available_text_height - total_text_height) * 2 // 3
            else:
                # If text is longer, start at top with margin
                text_start_y = text_area_y + 20  # 20px margin from top of text area
            
            # Ensure text doesn't go below the video bounds
            if text_start_y + total_text_height > height - 20:  # 20px margin from bottom
                text_start_y = height - total_text_height - 20
            
            # Draw each line of text with proper positioning
            current_y = text_start_y
            
            for line_idx, line in enumerate(lines):
                if line.strip():  # Only draw non-empty lines
                    # Word wrap the line if it's too long for the video width
                    wrapped_lines = self._wrap_text(draw, line, font, max_line_width)
                    
                    # Draw each wrapped line
                    for wrap_idx, wrapped_line in enumerate(wrapped_lines):
                        # Get text bounding box to center it horizontally
                        bbox = draw.textbbox((0, 0), wrapped_line, font=font)
                        text_width = bbox[2] - bbox[0]
                        text_x = (width - text_width) // 2
                        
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
            # Create blue rectangle at the top
            rect_height = int(height * 0.4)
            rect_width = width
            rect_y = 0
            blue_color = (139, 69, 19)  # Dark blue (BGR format)
            frame[rect_y:rect_y+rect_height, 0:rect_width] = blue_color
            
            # Add white border
            border_thickness = 5
            white_color = (255, 255, 255)
            frame[rect_y:rect_y+border_thickness, 0:rect_width] = white_color
            frame[rect_y+rect_height-border_thickness:rect_y+rect_height, 0:rect_width] = white_color
            frame[rect_y:rect_y+rect_height, 0:border_thickness] = white_color
            frame[rect_y:rect_y+rect_height, rect_width-border_thickness:rect_width] = white_color
            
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
                
                # Cache the font
                self.font_cache[font_key] = font
            
            # Use cached font
            font = self.font_cache[font_key]
            
            # Calculate text position
            bbox = draw.textbbox((0, 0), closing_text, font=font)
            text_width = bbox[2] - bbox[0]
            text_height = bbox[3] - bbox[1]
            
            # Position text in center of the blue rectangle
            text_x = (width - text_width) // 2
            text_y = rect_y + (rect_height - text_height) // 2
            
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
            
            # Resize image to fit only the top half of the video (like other images)
            image_width = width  # 1080px
            image_height = width  # 1080px (square, top half)
            img_resized = cv2.resize(img, (image_width, image_height), interpolation=cv2.INTER_LANCZOS4)
        
        # Calculate frames for the closing sequence
        total_frames = int(actual_duration * fps)
        print(f"DEBUG: Closing screen will be {actual_duration:.2f}s long (based on TTS audio), creating {total_frames} frames")
        
        # Create reverse spinning and zooming effect - ONLY for the image in top half
        print(f"DEBUG: Applying reverse spinning and zooming effects to closing screen over {total_frames} frames")
        
        # Calculate whoosh frames
        whoosh_frames = int(whoosh_duration * fps)
        print(f"DEBUG: Whoosh duration: {whoosh_duration:.2f}s = {whoosh_frames} frames")
        
        # Load font once per group (not every frame) - MOVE OUTSIDE THE LOOP
        if not hasattr(self, 'font_cache'):
            self.font_cache = {}
        
        font_key = f"{font_name}_{font_size}_{width}_{height}"
        if font_key not in self.font_cache:
            # Scale font size to match preview appearance in video (same as regular groups)
            preview_width = 400
            video_width = width  # This is 1080px
            scale_factor = video_width / preview_width  # 2.7x scaling
            scaled_font_size = int(font_size * scale_factor)
            
            print(f"DEBUG: Closing screen - Loading font once per group: {scaled_font_size} (from {font_size})")
            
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
            
            # Create the base frame with static text in bottom half
            base_frame = np.zeros((height, width, 3), dtype=np.uint8)
            
            # Apply transformation ONLY to the image in the top half
            image_center = (image_width // 2, image_height // 2)
            rotation_matrix = cv2.getRotationMatrix2D(image_center, angle, scale)
            
            # Transform only the image
            transformed_image = cv2.warpAffine(img_resized, rotation_matrix, (image_width, image_height))
            
            # Place the transformed image in the top half
            base_frame[0:image_height, 0:image_width] = transformed_image
            
            # Add the static text to the bottom half (no transformation)
            pil_frame = Image.fromarray(cv2.cvtColor(base_frame, cv2.COLOR_BGR2RGB))
            draw = ImageDraw.Draw(pil_frame)
            
            # Use cached font from outside the loop
            font = cached_font
            
            # Get scaled font size from the cached font
            scaled_font_size = int(font_size * (width / 400))  # Same scaling as above
            
            # Calculate text area (bottom half of video)
            text_area_y = image_height  # Start text area below the image
            text_area_height = height - text_area_y
            
            # Split text into lines for better display
            lines = closing_text.split('\n')
            if not lines:
                lines = [closing_text]
            
            # Calculate line height using the scaled font size
            line_height = int(scaled_font_size * line_spacing)
            
            # Calculate total text height including word wrapping
            max_line_width = width - 100  # 50px margin on each side
            total_wrapped_lines = 0
            for line in lines:
                if line.strip():
                    wrapped_lines = self._wrap_text(draw, line, font, max_line_width)
                    total_wrapped_lines += len(wrapped_lines)
                else:
                    total_wrapped_lines += 1  # Empty lines still take space
            
            total_text_height = total_wrapped_lines * line_height
            
            # Position text to better fill the text area
            available_text_height = height - text_area_y - 40  # 20px margin top and bottom
            
            # Position text to use more of the available space - start lower
            if total_text_height < available_text_height:
                # If text is shorter, position it lower in the text area (2/3 down)
                text_start_y = text_area_y + 20 + (available_text_height - total_text_height) * 2 // 3
            else:
                # If text is longer, start at top with margin
                text_start_y = text_area_y + 20  # 20px margin from top of text area
            
            # Ensure text doesn't go below the video bounds
            if text_start_y + total_text_height > height - 20:  # 20px margin from bottom
                text_start_y = height - total_text_height - 20
            
            # Draw each line of text with proper positioning
            current_y = text_start_y
            
            for line_idx, line in enumerate(lines):
                if line.strip():  # Only draw non-empty lines
                    # Word wrap the line if it's too long for the video width
                    wrapped_lines = self._wrap_text(draw, line, font, max_line_width)
                    
                    # Draw each wrapped line
                    for wrap_idx, wrapped_line in enumerate(wrapped_lines):
                        # Get text bounding box to center it horizontally
                        bbox = draw.textbbox((0, 0), wrapped_line, font=font)
                        text_width = bbox[2] - bbox[0]
                        text_x = (width - text_width) // 2
                        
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

    def create_video(self, groups_data, settings, output_path=None, frame_progress_callback=None):
        """Create video from groups data and settings"""
        try:
            # Validate inputs
            if not groups_data:
                raise ValueError("No groups data provided")

            # Get settings
            width = settings.get('width', 1080)
            height = settings.get('height', 1920)
            fps = settings.get('fps', 30)
            style = settings.get('style', 'standard')
            transition = settings.get('transition', 'crossfade')
            output_format = settings.get('output_format', 'mp4')
            output_folder = settings.get('output_folder', 'output')

            # Ensure output directory exists
            os.makedirs(output_folder, exist_ok=True)

            # Generate output filename
            if output_path is None:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                output_filename = f"video_{timestamp}.{output_format}"
                output_path = os.path.join(output_folder, output_filename)

            # Initialize audio files list for later audio addition
            self.audio_files = []
            
            # Initialize global word tracking for highlighting
            self._global_word_offset = 0
            self._global_word_count = 0
            self._total_words_processed = 0

            # Create video writer
            fourcc = cv2.VideoWriter_fourcc(*'mp4v')
            out = cv2.VideoWriter(output_path, fourcc, fps, (width, height))

            if not out.isOpened():
                raise ValueError("Failed to create video writer")

            # Get opening/closing screen settings
            add_opening_screen = settings.get('add_opening_screen', False)
            add_closing_screen = settings.get('add_closing_screen', False)
            opening_duration = settings.get('opening_duration', 3.0)
            closing_duration = settings.get('closing_duration', 2.0)

            # Extract text and font settings from first and last groups
            opening_text = "Welcome"  # Default fallback
            closing_text = "Thanks for watching!"  # Default fallback
            first_group_font = 'Arial'
            first_group_font_size = 80
            first_group_line_spacing = 1.2
            last_group_font = 'Arial'
            last_group_font_size = 80
            last_group_line_spacing = 1.2

            if groups_data and len(groups_data) > 0:
                # Get text and font settings from first group
                first_group = groups_data[0]
                first_group_text = first_group.get('text', '').strip()
                if first_group_text:
                    opening_text = first_group_text
                    print(f"DEBUG: Using text from first group for opening screen: '{opening_text}'")
                
                first_group_font = first_group.get('font', 'Arial')
                first_group_font_size = first_group.get('font_size', 80)
                first_group_line_spacing = first_group.get('line_spacing', 1.2)

                # Get text and font settings from last group
                last_group = groups_data[-1]
                last_group_text = last_group.get('text', '').strip()
                if last_group_text:
                    closing_text = last_group_text
                    print(f"DEBUG: Using text from last group for closing screen: '{closing_text}'")
                
                last_group_font = last_group.get('font', 'Arial')
                last_group_font_size = last_group.get('font_size', 80)
                last_group_line_spacing = last_group.get('line_spacing', 1.2)

            # Find first and last images
            first_image_path = None
            last_image_path = None
            
            if groups_data and len(groups_data) > 0:
                # Get first image from first group
                first_group_images = groups_data[0].get('images', [])
                if first_group_images:
                    first_image_path = first_group_images[0]
                    print(f"DEBUG: Found first image: {first_image_path}")
                
                # Get last image from last group
                last_group_images = groups_data[-1].get('images', [])
                if last_group_images:
                    last_image_path = last_group_images[-1]  # Use last image from last group
                    print(f"DEBUG: Found last image: {last_image_path}")

            # Create opening screen if enabled
            if add_opening_screen and first_image_path:
                print(f"DEBUG: Opening screen enabled: True")
                if frame_progress_callback:
                    frame_progress_callback(60, "Creating opening screen...")
                
                # Get the first group's audio path
                first_group_audio_path = os.path.join("output", "audio_group_0.wav")
                if not os.path.exists(first_group_audio_path):
                    print(f"DEBUG: Warning: First group audio not found: {first_group_audio_path}")
                    first_group_audio_path = None
                
                self.create_opening_screen(first_image_path, opening_text, opening_duration, width, height, fps, out, 
                                        first_group_font, first_group_font_size, first_group_line_spacing, first_group_audio_path)

            # Process each group (skip first and last if opening/closing screens are enabled)
            for group_idx, group_data in enumerate(groups_data):
                # Skip first group if opening screen is enabled
                if add_opening_screen and group_idx == 0:
                    print(f"DEBUG: Skipping Group {group_idx + 1} (handled by opening screen)")
                    continue
                
                # Skip last group if closing screen is enabled
                if add_closing_screen and group_idx == len(groups_data) - 1:
                    print(f"DEBUG: Skipping Group {group_idx + 1} (handled by closing screen)")
                    continue
                
                if frame_progress_callback:
                    frame_progress_callback(60 + (group_idx * 10), f"Processing Group {group_idx + 1}/{len(groups_data)}")

                images = group_data.get('images', [])
                text = group_data.get('text', '')
                font_name = group_data.get('font', 'Arial')
                font_size = group_data.get('font_size', 80)  # Use font size from group
                line_spacing = group_data.get('line_spacing', 1.2)  # Use line spacing from group

                print(f"DEBUG: Group {group_idx + 1} - Font: {font_name}, Size: {font_size}, Spacing: {line_spacing}")

                if not images:
                    continue

                # Generate TTS audio for this group's text
                if text.strip():
                    print(f"DEBUG: Generating TTS for group {group_idx + 1}: '{text[:50]}...'")
                    # Use audio files from output folder instead of temp directory
                    audio_path = os.path.join("output", f"audio_group_{group_idx}.wav")
                    print(f"DEBUG: Audio file will be read from: {audio_path}")
                    
                    audio_generated = False
                    
                    # TTS audio generation is now handled by tts_engines.py
                    # Audio files should already be generated by the calling code
                    if not os.path.exists(audio_path):
                        print(f"DEBUG: Audio file not found: {audio_path}")
                        raise FileNotFoundError(f"Audio file not found: {audio_path}")
                    
                    audio_generated = True
                    # Add to audio files list for later video audio addition
                    # voice_duration will be calculated later
                    self.audio_files.append((audio_path, None))
                    
                    # Get the actual duration of the generated audio file
                    voice_duration = None
                    
                    # Check if audio file exists
                    if not os.path.exists(audio_path):
                        print(f"DEBUG: Audio file does not exist: {audio_path}")
                        raise FileNotFoundError(f"Audio file not found: {audio_path}")
                    
                    # Read the actual duration using mutagen
                    try:
                        print(f"DEBUG: Reading actual audio duration from: {audio_path}")
                        
                        # Try to read duration using mutagen
                        if MUTAGEN_AVAILABLE:
                            try:
                                # Since Azure TTS generates WAV files, try WAV first
                                if audio_path.lower().endswith('.wav'):
                                    # Try as WAV
                                    audio = WAVE(audio_path)
                                    voice_duration = audio.info.length
                                    print(f"DEBUG: Read WAV duration with mutagen: {voice_duration:.2f}s")
                                elif audio_path.lower().endswith('.mp3'):
                                    # Try as MP3
                                    audio = MP3(audio_path)
                                    voice_duration = audio.info.length
                                    print(f"DEBUG: Read MP3 duration with mutagen: {voice_duration:.2f}s")
                                else:
                                    # Try WAV first, then MP3 as fallback
                                    try:
                                        audio = WAVE(audio_path)
                                        voice_duration = audio.info.length
                                        print(f"DEBUG: Read WAV duration with mutagen: {voice_duration:.2f}s")
                                    except:
                                        audio = MP3(audio_path)
                                        voice_duration = audio.info.length
                                        print(f"DEBUG: Read MP3 duration with mutagen: {voice_duration:.2f}s")
                            except Exception as mutagen_e:
                                print(f"DEBUG: mutagen failed: {mutagen_e}")
                                raise mutagen_e
                        else:
                            raise ImportError("mutagen not available")
                            
                    except Exception as e:
                        print(f"DEBUG: ERROR reading audio duration: {e}")
                        import traceback
                        print(f"DEBUG: Error traceback: {traceback.format_exc()}")
                        raise Exception(f"Failed to read audio duration: {e}")
                else:
                    # No text, use default duration
                    voice_duration = 3.0
                    print(f"DEBUG: No text for group {group_idx + 1}, using default duration: {voice_duration}s")

                # Calculate how long each image should be shown
                if len(images) > 1:
                    image_duration = voice_duration / len(images)
                else:
                    image_duration = voice_duration

                # Process all images in the group
                if not images:
                    print(f"Warning: No images found for group {group_idx + 1}")
                    continue

                # Calculate how long each image should be shown
                if len(images) > 1:
                    image_duration = voice_duration / len(images)
                else:
                    image_duration = voice_duration

                # Calculate frames per image
                frames_per_image = int(fps * image_duration)
                total_frames_needed = int(fps * voice_duration)

                print(f"DEBUG: Group {group_idx + 1} - {len(images)} images, {frames_per_image} frames per image, {total_frames_needed} total frames")

                # Get transition settings
                transition_type = settings.get('transition', 'crossfade')
                transition_duration = settings.get('transition_duration', 0.5)
                transition_frames = int(transition_duration * fps)
                
                # Get text display mode
                text_display_mode = settings.get('text_display', 'show_all')
                
                print(f"DEBUG: Transition: {transition_type}, Duration: {transition_duration}s, Frames: {transition_frames}")
                
                # Load all images for this group
                group_images = []
                for img_path in images:
                    if not os.path.exists(img_path):
                        print(f"Warning: Image not found: {img_path}")
                        continue
                    
                    img = cv2.imread(img_path)
                    if img is None:
                        print(f"Warning: Failed to load image: {img_path}")
                        continue

                    # Resize image to fit top half
                    img_resized = cv2.resize(img, (width, width), interpolation=cv2.INTER_LANCZOS4)
                    group_images.append(img_resized)
                
                if not group_images:
                    print(f"Warning: No valid images found for group {group_idx + 1}")
                    continue
                
                # Process each image in the group with transitions
                frame_count = 0
                for img_idx, img_resized in enumerate(group_images):
                    # Calculate frames for this image
                    if img_idx == len(group_images) - 1:
                        # Last image gets remaining frames
                        current_image_frames = total_frames_needed - frame_count
                    else:
                        current_image_frames = frames_per_image
                    
                    print(f"DEBUG: Image {img_idx + 1}/{len(group_images)} - {current_image_frames} frames")
                    
                    # Create frames for this image
                    for frame_idx in range(current_image_frames):
                        # Create the base frame
                        frame = np.zeros((height, width, 3), dtype=np.uint8)

                        # Place image in the top section
                        frame[0:width, 0:width] = img_resized
                        
                        # Calculate current time for text display
                        current_time = (frame_count + frame_idx) / fps
                        
                        # Add text overlay with timing information
                        frame = self._add_text_overlay(frame, text, font_name, font_size, line_spacing, width, height, width,
                                                     text_display_mode, current_time, voice_duration)
                        
                        # Write the frame
                        out.write(frame)
                    
                    frame_count += current_image_frames
                    
                    # Add transition to next image (except for the last image)
                    if img_idx < len(group_images) - 1 and transition_frames > 0:
                        print(f"DEBUG: Adding {transition_type} transition between images {img_idx + 1} and {img_idx + 2}")
                        
                        # Get next image for transition
                        next_img = group_images[img_idx + 1]
                        
                        # Create a base frame with current image for transition
                        current_frame = np.zeros((height, width, 3), dtype=np.uint8)
                        current_frame[0:width, 0:width] = img_resized
                        current_time = (frame_count + current_image_frames) / fps
                        current_frame = self._add_text_overlay(current_frame, text, font_name, font_size, line_spacing, width, height, width,
                                                             text_display_mode, current_time, voice_duration)
                        
                        # Create transition frames
                        for trans_idx in range(transition_frames):
                            frame_progress = trans_idx / transition_frames
                            
                            if transition_type == 'crossfade':
                                # Crossfade transition
                                alpha = frame_progress
                                # Create next frame with text overlay
                                next_frame = np.zeros((height, width, 3), dtype=np.uint8)
                                next_frame[0:width, 0:width] = next_img
                                next_time = (frame_count + current_image_frames + trans_idx) / fps
                                next_frame = self._add_text_overlay(next_frame, text, font_name, font_size, line_spacing, width, height, width,
                                                                  text_display_mode, next_time, voice_duration)
                                
                                transition_frame = cv2.addWeighted(current_frame, 1 - alpha, next_frame, alpha, 0)
                            
                            elif transition_type == 'slide':
                                # Slide transition (slide current image out, new image in)
                                slide_offset = int(frame_progress * width)
                                transition_frame = np.zeros((height, width, 3), dtype=np.uint8)
                                
                                # Place current image (sliding out)
                                if slide_offset < width:
                                    transition_frame[0:width, slide_offset:width] = img_resized[:, :width-slide_offset]
                                
                                # Place next image (sliding in)
                                if slide_offset > 0:
                                    transition_frame[0:width, 0:slide_offset] = next_img[:, width-slide_offset:]
                                
                                # Add text overlay to transition frame
                                transition_time = (frame_count + current_image_frames + trans_idx) / fps
                                transition_frame = self._add_text_overlay(transition_frame, text, font_name, font_size, line_spacing, width, height, width,
                                                                        text_display_mode, transition_time, voice_duration)
                            
                            elif transition_type == 'fade':
                                # Fade transition (fade out current, fade in next)
                                if frame_progress < 0.5:
                                    # Fade out current image
                                    alpha = 1.0 - (frame_progress * 2)
                                    black_frame = np.zeros((height, width, 3), dtype=np.uint8)
                                    transition_frame = cv2.addWeighted(current_frame, alpha, black_frame, 1 - alpha, 0)
                                else:
                                    # Fade in next image
                                    alpha = (frame_progress - 0.5) * 2
                                    # Create next frame with text overlay
                                    next_frame = np.zeros((height, width, 3), dtype=np.uint8)
                                    next_frame[0:width, 0:width] = next_img
                                    next_time = (frame_count + current_image_frames + trans_idx) / fps
                                    next_frame = self._add_text_overlay(next_frame, text, font_name, font_size, line_spacing, width, height, width,
                                                                      text_display_mode, next_time, voice_duration)
                                    
                                    black_frame = np.zeros((height, width, 3), dtype=np.uint8)
                                    transition_frame = cv2.addWeighted(black_frame, 1 - alpha, next_frame, alpha, 0)
                            
                            else:
                                # Default to crossfade
                                alpha = frame_progress
                                # Create next frame with text overlay
                                next_frame = np.zeros((height, width, 3), dtype=np.uint8)
                                next_frame[0:width, 0:width] = next_img
                                next_time = (frame_count + current_image_frames + trans_idx) / fps
                                next_frame = self._add_text_overlay(next_frame, text, font_name, font_size, line_spacing, width, height, width,
                                                                  text_display_mode, next_time, voice_duration)
                                
                                transition_frame = cv2.addWeighted(current_frame, 1 - alpha, next_frame, alpha, 0)
                            
                            # Write transition frame
                            out.write(transition_frame)
                        
                        # Update frame count for transition frames
                        frame_count += transition_frames

            # Create closing screen if enabled
            if add_closing_screen and last_image_path:
                print(f"DEBUG: Closing screen enabled: True")
                if frame_progress_callback:
                    frame_progress_callback(135, "Creating closing screen...")
                
                # Get the last group's audio path
                last_group_idx = len(groups_data) - 1
                last_group_audio_path = os.path.join("output", f"audio_group_{last_group_idx}.wav")
                if not os.path.exists(last_group_audio_path):
                    print(f"DEBUG: Warning: Last group audio not found: {last_group_audio_path}")
                    last_group_audio_path = None
                
                self.create_closing_screen(last_image_path, closing_text, closing_duration, width, height, fps, out, 
                                        last_group_font, last_group_font_size, last_group_line_spacing, last_group_audio_path)

            # Release video writer
            out.release()

            # Add audio to the video if we have audio files
            print(f"DEBUG: Audio files list: {self.audio_files if hasattr(self, 'audio_files') else 'No audio_files attribute'}")
            if hasattr(self, 'audio_files') and self.audio_files:
                try:
                    print(f"DEBUG: Adding audio to video... Found {len(self.audio_files)} audio files")
                    # Close the video writer before adding audio
                    out.release()
                    self._add_audio_to_video(output_path)
                    print("DEBUG: Audio added successfully!")
                except Exception as e:
                    print(f"DEBUG: Failed to add audio: {e}")
                    import traceback
                    print(f"DEBUG: Audio error traceback: {traceback.format_exc()}")
            else:
                print("DEBUG: No audio files to add to video")
                # Make sure to close the video writer
                out.release()

            print(f"Video created successfully: {output_path}")
            return output_path

        except Exception as e:
            print(f"Error creating video: {e}")
            raise

    def _add_text_overlay(self, frame, text, font_name, font_size, line_spacing, width, height, image_height, 
                         text_display_mode='show_all', current_time=0, total_duration=0):
        """Add text overlay to a frame with different display modes"""
        # Convert to PIL for text overlay
        frame_pil = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
        draw = ImageDraw.Draw(frame_pil)

        # Scale font size to match preview appearance in video
        preview_width = 400
        video_width = width  # This is 1080px
        scale_factor = video_width / preview_width  # 2.7x scaling
        scaled_font_size = int(font_size * scale_factor)
        
        # Load font (cached per group to avoid reloading)
        font_cache_key = f"{font_name}_{scaled_font_size}"
        if not hasattr(self, 'font_cache'):
            self.font_cache = {}
        
        if font_cache_key not in self.font_cache:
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
            
            self.font_cache[font_cache_key] = font
        else:
            font = self.font_cache[font_cache_key]

        # Calculate text area (bottom half of video)
        text_area_y = image_height
        text_area_height = height - text_area_y

        # Split text into lines for better display
        lines = text.split('\n')
        if not lines:
            lines = [text]

        # Calculate line height using the scaled font size
        line_height = int(scaled_font_size * line_spacing)
        
        # Handle different text display modes
        if text_display_mode == 'frame_progressive':
            # Progressive mode: show words as they are being read
            lines = self._get_frame_progressive_text(text, current_time, total_duration)
        elif text_display_mode == 'highlight':
            # Highlight mode: show all words but highlight current word
            lines = text.split('\n')
            
            # Calculate current word index based on global position
            words_in_this_text = len(text.split())
            self._current_word_index = self._get_current_word_index(text, current_time, total_duration)
        else:
            # Show all mode: display all text at once
            lines = text.split('\n')
        
        # Calculate total text height including word wrapping
        max_line_width = width - 100  # 50px margin on each side
        total_wrapped_lines = 0
        for line in lines:
            if line.strip():
                wrapped_lines = self._wrap_text(draw, line, font, max_line_width)
                total_wrapped_lines += len(wrapped_lines)
            else:
                total_wrapped_lines += 1  # Empty lines still take space
        
        total_text_height = total_wrapped_lines * line_height

        # Position text to better fill the text area - reduce gap under image
        available_text_height = height - text_area_y - 40  # 20px margin top and bottom
        
        # For frame_progressive mode, always start at the top
        if text_display_mode == 'frame_progressive':
            text_start_y = text_area_y + 10  # Reduced margin from top
        else:
            # Position text higher to reduce gap under image
            if total_text_height < available_text_height:
                # If text is shorter, position it higher in the text area (1/3 down instead of 2/3)
                text_start_y = text_area_y + 10 + (available_text_height - total_text_height) * 1 // 3
            else:
                # If text is longer, start at top with smaller margin
                text_start_y = text_area_y + 10  # Reduced margin from top of text area
            
            # Ensure text doesn't go below the video bounds
            if text_start_y + total_text_height > height - 20:  # 20px margin from bottom
                text_start_y = height - total_text_height - 20
        
        # Initialize word counter for highlighting
        if text_display_mode == 'highlight':
            self._global_word_counter = 0

        # Draw each line of text with proper positioning
        current_y = text_start_y
        
        for line_idx, line in enumerate(lines):
            if line.strip():  # Only draw non-empty lines
                # Word wrap the line if it's too long for the video width
                wrapped_lines = self._wrap_text(draw, line, font, max_line_width)
                
                # Draw each wrapped line
                for wrap_idx, wrapped_line in enumerate(wrapped_lines):
                    # Get text bounding box to center it horizontally
                    bbox = draw.textbbox((0, 0), wrapped_line, font=font)
                    text_width = bbox[2] - bbox[0]
                    text_x = (width - text_width) // 2

                    # Draw text with white color and black outline for better visibility
                    outline_color = (0, 0, 0)  # Black outline
                    text_color = (255, 255, 255)  # White text
                    
                    # Handle highlighting for highlight mode
                    if text_display_mode == 'highlight' and hasattr(self, '_current_word_index'):
                        # Split the line into words for highlighting
                        words = wrapped_line.split()
                        if words:
                            # Draw each word with appropriate color
                            for word_idx, word in enumerate(words):
                                # Calculate word position
                                if word_idx == 0:
                                    word_x = text_x
                                else:
                                    # Calculate position of this word
                                    preceding_text = ' '.join(words[:word_idx])
                                    word_x = text_x + draw.textlength(preceding_text + ' ', font=font)
                                
                                # Check if this is the current word to highlight
                                # Use global word counter to ensure only one word is highlighted
                                self._global_word_counter += 1
                                is_highlighted = (self._current_word_index >= 0 and 
                                                self._global_word_counter - 1 == self._current_word_index)
                                
                                if is_highlighted:
                                    # Highlighted word - use softer yellow glow effect
                                    glow_color = (200, 200, 0)  # Softer yellow glow
                                    
                                    # Draw glow effect (multiple layers with different intensities)
                                    for glow_radius in range(6, 0, -1):  # Reduced from 8 to 6 pixel radius
                                        glow_alpha = int(180 * (1 - glow_radius / 6))  # Reduced brightness from 255 to 180
                                        
                                        # Draw glow in all directions
                                        for dx in range(-glow_radius, glow_radius + 1):
                                            for dy in range(-glow_radius, glow_radius + 1):
                                                if dx*dx + dy*dy <= glow_radius*glow_radius:  # Circular glow
                                                    draw.text((word_x + dx, current_y + dy), word, fill=glow_color, font=font)
                                    
                                    # Draw the main highlighted word in softer yellow
                                    draw.text((word_x, current_y), word, fill=(220, 220, 0), font=font)
                                else:
                                    # Normal word
                                    # Draw outline
                                    for dx in [-2, -1, 0, 1, 2]:
                                        for dy in [-2, -1, 0, 1, 2]:
                                            if dx != 0 or dy != 0:
                                                draw.text((word_x + dx, current_y + dy), word, fill=outline_color, font=font)
                                    
                                    # Draw main text
                                    draw.text((word_x, current_y), word, fill=text_color, font=font)
                        else:
                            # No words in line, draw normally
                            # Draw outline (slightly larger)
                            for dx in [-2, -1, 0, 1, 2]:
                                for dy in [-2, -1, 0, 1, 2]:
                                    if dx != 0 or dy != 0:
                                        draw.text((text_x + dx, current_y + dy), wrapped_line, fill=outline_color, font=font)
                            
                            # Draw main text
                            draw.text((text_x, current_y), wrapped_line, fill=text_color, font=font)
                    else:
                        # Normal drawing for non-highlight modes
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
        return cv2.cvtColor(np.array(frame_pil), cv2.COLOR_RGB2BGR)

    def _get_frame_progressive_text(self, text, current_time, total_duration):
        """Get frame_progressive text based on current time"""
        if total_duration <= 0:
            return [text]
        
        # Calculate how much of the text should be shown
        frame_progress = current_time / total_duration
        frame_progress = min(1.0, max(0.0, frame_progress))  # Clamp between 0 and 1
        
        # Split text into words
        words = text.split()
        if not words:
            return [text]
        
        # Calculate how many words should be shown
        words_to_show = int(len(words) * frame_progress)
        words_to_show = min(len(words), max(0, words_to_show))
        
        # Get the words to display
        displayed_words = words[:words_to_show]
        
        # Join words back into text
        if displayed_words:
            return [' '.join(displayed_words)]
        else:
            return ['']
    
    def _get_current_word_index(self, text, current_time, total_duration):
        """Get the index of the current word being read"""
        if total_duration <= 0:
            return -1
        
        # Calculate which word should be highlighted
        frame_progress = current_time / total_duration
        frame_progress = min(1.0, max(0.0, frame_progress))
        
        # Split text into words
        words = text.split()
        if not words:
            return -1
        
        # Calculate which word should be highlighted
        current_word_index = int(len(words) * frame_progress)
        current_word_index = min(len(words) - 1, max(0, current_word_index))
        
        return current_word_index
    
    def _calculate_line_and_word_position(self, text, global_word_index):
        """Calculate which line and word within that line should be highlighted"""
        if global_word_index < 0:
            self._target_line_index = -1
            self._target_word_in_line = -1
            return
        
        # Split text into lines and track word positions
        lines = text.split('\n')
        word_count = 0
        
        for line_idx, line in enumerate(lines):
            words_in_line = line.split()
            for word_in_line_idx, word in enumerate(words_in_line):
                if word_count == global_word_index:
                    self._target_line_index = line_idx
                    self._target_word_in_line = word_in_line_idx
                    return
                word_count += 1
        
        # If we get here, the word index is beyond the text
        self._target_line_index = -1
        self._target_word_in_line = -1

    def _get_highlighted_text(self, text, current_time, total_duration):
        """Get text with current word highlighted"""
        if total_duration <= 0:
            return text.split('\n')
        
        # Calculate which word should be highlighted
        frame_progress = current_time / total_duration
        frame_progress = min(1.0, max(0.0, frame_progress))
        
        # Split text into words
        words = text.split()
        if not words:
            return text.split('\n')
        
        # Calculate which word should be highlighted
        current_word_index = int(len(words) * frame_progress)
        current_word_index = min(len(words) - 1, max(0, current_word_index))
        
        # For now, return the original text - highlighting will be handled in drawing
        return text.split('\n')

    def _wrap_text(self, draw, text, font, max_width):
        """Wrap text to fit within the specified width"""
        words = text.split()
        lines = []
        current_line = ""
        
        for word in words:
            test_line = current_line + " " + word if current_line else word
            bbox = draw.textbbox((0, 0), test_line, font=font)
            text_width = bbox[2] - bbox[0]
            
            if text_width <= max_width:
                current_line = test_line
            else:
                if current_line:
                    lines.append(current_line)
                current_line = word
        
        if current_line:
            lines.append(current_line)
        
        return lines if lines else [text]
    
    def _generate_local_audio(self, text, output_path):
        """Generate audio using local TTS - DEPRECATED, use tts_engines.py instead"""
        raise NotImplementedError("Local TTS generation is deprecated. Use tts_engines.py with Azure TTS instead.")
    


    def cleanup(self):
        """Clean up temporary files"""
        try:
            import shutil
            shutil.rmtree(self.temp_dir, ignore_errors=True)
        except:
            pass
    
    def _add_audio_to_video(self, video_path):
        """Add audio to the video using moviepy"""
        try:
            if not MOVIEPY_AVAILABLE:
                print("DEBUG: moviepy not available, skipping audio addition")
                return
            
            # Load the video
            video = VideoFileClip(video_path)
            
            # Create audio clips from the generated audio files
            audio_clips = []
            for audio_file, duration in self.audio_files:
                if os.path.exists(audio_file):
                    audio_clip = AudioFileClip(audio_file)
                    audio_clips.append(audio_clip)
            
            if audio_clips:
                # Concatenate all audio clips
                final_audio = concatenate_audioclips(audio_clips)
                
                # Set the audio to the video
                video_with_audio = video
                video_with_audio.audio = final_audio
                
                # Create temporary output path
                temp_output = video_path.replace('.mp4', '_with_audio.mp4')
                
                # Write the video with audio
                video_with_audio.write_videofile(temp_output, codec='libx264', audio_codec='aac')
                
                # Replace the original file
                import shutil
                shutil.move(temp_output, video_path)
                
                # Clean up
                video.close()
                final_audio.close()
                for clip in audio_clips:
                    clip.close()
                    
                print(f"DEBUG: Audio successfully added to video: {video_path}")
            else:
                print("DEBUG: No audio clips to add")
                video.close()
                
        except Exception as e:
            print(f"DEBUG: Error adding audio to video: {e}")
            # If audio addition fails, the video will still be created without audio
