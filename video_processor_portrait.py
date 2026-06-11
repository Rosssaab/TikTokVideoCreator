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

SILENCE_MARKER = "__SILENCE__"


class PortraitVideoProcessor:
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
        
        if group_audio_path and os.path.exists(group_audio_path):
            group_audio_duration = self._read_wav_duration(group_audio_path)
            print(f"DEBUG: Group audio duration: {group_audio_duration:.2f}s")
        else:
            print(f"DEBUG: No group audio provided, using default duration: {duration}s")
            group_audio_duration = duration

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
            # Split into two phases: spinning (during whoosh) and word highlighting (during voice)
            if frame_idx < whoosh_frames:
                # Spinning phase - during whoosh.mp3
                whoosh_frame_progress = frame_idx / whoosh_frames
                angle = whoosh_frame_progress * 1080  # 3 full rotations (1080 degrees) during whoosh
                scale = 0.5 + 0.5 * whoosh_frame_progress  # Start at 50%, zoom to 100%
                
                if frame_idx % 90 == 0:  # Every 3 seconds (30 fps)
                    print(f"DEBUG: Spinning Frame {frame_idx}/{whoosh_frames} - Angle: {angle:.1f}°, Scale: {scale:.2f}x")
            else:
                # Static phase - during voice (no spinning, just static image)
                angle = 0  # No rotation
                scale = 1.0  # Full size
                
                if frame_idx == whoosh_frames:
                    print(f"DEBUG: Starting static phase at frame {whoosh_frames}")
            
            if frame_idx % 90 == 0:  # Every 3 seconds (30 fps)
                print(f"DEBUG: Frame {frame_idx}/{total_frames} - Angle: {angle:.1f}°, Scale: {scale:.2f}x")
            
            # Create the base frame
            base_frame = np.zeros((height, width, 3), dtype=np.uint8)
            
            # Apply transformation ONLY to the image in the top half
            image_center = (image_width // 2, image_height // 2)
            rotation_matrix = cv2.getRotationMatrix2D(image_center, angle, scale)
            
            # Transform only the image
            transformed_image = cv2.warpAffine(img_resized, rotation_matrix, (image_width, image_height))
            
            # Place the transformed image in the top half
            base_frame[0:image_height, 0:image_width] = transformed_image
            
            # Calculate current time for text overlay
            current_time = frame_idx / fps
            
            # Use the word highlighting system for text overlay
            if frame_idx < whoosh_frames:
                # During whoosh - no text, just spinning image
                final_frame = base_frame
            else:
                # During voice - use word highlighting with proper timing
                # Calculate time relative to voice start (after whoosh)
                voice_time = current_time - whoosh_duration
                final_frame = self._add_text_overlay(base_frame, opening_text, font_name, font_size, line_spacing, 
                                                   width, height, image_height, 'highlight', voice_time, group_audio_duration)
            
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
        self._last_opening_screen_frames = total_frames

    def create_closing_screen(self, last_image_path, closing_text, duration, width, height, fps, out, font_name='Arial', font_size=80, line_spacing=1.2, group_audio_path=None):
        """Create closing screen with spinning and zooming effect using the last image"""

        
        print(f"DEBUG: Creating closing screen with last image: '{last_image_path}'")
        print(f"DEBUG: Closing text: '{closing_text}'")
        print(f"DEBUG: Font settings - Name: {font_name}, Size: {font_size}, Spacing: {line_spacing}")

        whoosh_duration = 0.5
        whoosh_path = "whoosh.mp3"
        if os.path.exists(whoosh_path):
            whoosh_duration = self._read_wav_duration(whoosh_path) if whoosh_path.lower().endswith('.wav') else 0.5
            if MUTAGEN_AVAILABLE and whoosh_path.lower().endswith('.mp3'):
                try:
                    whoosh_duration = MP3(whoosh_path).info.length
                except Exception:
                    whoosh_duration = 0.5
            print(f"DEBUG: Whoosh duration: {whoosh_duration:.2f}s")

        if group_audio_path and os.path.exists(group_audio_path):
            group_audio_duration = self._read_wav_duration(group_audio_path)
            print(f"DEBUG: Group audio duration: {group_audio_duration:.2f}s")
        else:
            print(f"DEBUG: No group audio provided, using default duration: {duration}s")
            group_audio_duration = duration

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
        print(f"DEBUG: Closing screen will be {actual_duration:.2f}s long (based on recorded audio), creating {total_frames} frames")
        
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
            # Split into two phases: spinning (during whoosh) and word highlighting (during voice)
            if frame_idx < whoosh_frames:
                # Spinning phase - during whoosh.mp3
                whoosh_frame_progress = frame_idx / whoosh_frames
                angle = whoosh_frame_progress * 1080  # 3 full rotations (1080 degrees) during whoosh
                scale = 0.5 + 0.5 * whoosh_frame_progress  # Start at 50%, zoom to 100%
                
                if frame_idx % 90 == 0:  # Every 3 seconds (30 fps)
                    print(f"DEBUG: Closing Spinning Frame {frame_idx}/{whoosh_frames} - Angle: {angle:.1f}°, Scale: {scale:.2f}x")
            else:
                # Static phase - during voice (no spinning, just static image)
                angle = 0  # No rotation
                scale = 1.0  # Full size
                
                if frame_idx == whoosh_frames:
                    print(f"DEBUG: Closing screen - Starting static phase at frame {whoosh_frames}")
            
            if frame_idx % 90 == 0:  # Every 3 seconds (30 fps)
                print(f"DEBUG: Closing Frame {frame_idx}/{total_frames} - Angle: {angle:.1f}°, Scale: {scale:.2f}x")
            
            # Create the base frame
            base_frame = np.zeros((height, width, 3), dtype=np.uint8)
            
            # Apply transformation ONLY to the image in the top half
            image_center = (image_width // 2, image_height // 2)
            rotation_matrix = cv2.getRotationMatrix2D(image_center, angle, scale)
            
            # Transform only the image
            transformed_image = cv2.warpAffine(img_resized, rotation_matrix, (image_width, image_height))
            
            # Place the transformed image in the top half
            base_frame[0:image_height, 0:image_width] = transformed_image
            
            # Calculate current time for text overlay
            current_time = frame_idx / fps
            
            # Use the word highlighting system for text overlay
            if frame_idx < whoosh_frames:
                # During whoosh - no text, just spinning image
                final_frame = base_frame
            else:
                # During voice - use word highlighting with proper timing
                # Calculate time relative to voice start (after whoosh)
                voice_time = current_time - whoosh_duration
                print(f"DEBUG: Closing screen - frame {frame_idx}, current_time: {current_time:.2f}s, whoosh_duration: {whoosh_duration:.2f}s, voice_time: {voice_time:.2f}s")
                final_frame = self._add_text_overlay(base_frame, closing_text, font_name, font_size, line_spacing, 
                                                   width, height, image_height, 'highlight', voice_time, group_audio_duration)
            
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

            from video_formats import resolve_output_dimensions, normalize_output_quality, get_encoding_crf

            wav_folder = settings.get('wav_files_folder')
            self.output_dir = wav_folder or ''
            self._groups_data = list(groups_data)

            format_name = settings.get('format', settings.get('video_format', 'TikTok Portrait (9:16)'))
            self._output_quality = normalize_output_quality(settings.get('quality', 'medium'))
            width, height = resolve_output_dimensions(format_name, self._output_quality)
            fps = settings.get('fps', 30)
            print(
                f"DEBUG: Video output dimensions: {width}x{height} ({format_name}, "
                f"quality={self._output_quality}, crf={get_encoding_crf(self._output_quality)})"
            )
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
            self._voice_enhancement = settings.get("voice_enhancement")
            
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
                first_group = groups_data[0]
                first_group_text = self._slide_caption_text(first_group, 0)
                if first_group_text:
                    opening_text = first_group_text
                    print(f"DEBUG: Using text from first image for opening screen: '{opening_text}'")
                
                first_group_font = first_group.get('font', 'Arial')
                first_group_font_size = first_group.get('font_size', 80)
                first_group_line_spacing = first_group.get('line_spacing', 1.2)

                last_group = groups_data[-1]
                last_images = last_group.get('images', [])
                last_img_idx = max(0, len(last_images) - 1)
                last_group_text = self._slide_caption_text(last_group, last_img_idx)
                if last_group_text:
                    closing_text = last_group_text
                    print(f"DEBUG: Using text from last image for closing screen: '{closing_text}'")
                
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

            per_image_mode = self._groups_use_per_image(groups_data)

            if add_opening_screen and first_image_path and not per_image_mode:
                print("DEBUG: Opening screen enabled: True")
                if frame_progress_callback:
                    frame_progress_callback(60, "Creating opening screen...")
                first_group_audio_path = self._slide_audio_path(0, 0)
                if not first_group_audio_path:
                    print("DEBUG: Warning: First slide audio not found for opening screen")
                self.create_opening_screen(
                    first_image_path, opening_text, opening_duration, width, height, fps, out,
                    first_group_font, first_group_font_size, first_group_line_spacing, first_group_audio_path,
                )
            elif add_opening_screen and per_image_mode:
                print("DEBUG: Per-image mode — using full portrait slides (no square opening screen)")

            opening_screen_frames = getattr(self, '_last_opening_screen_frames', 0) if not per_image_mode else 0

            # Initialize global frame counter to track total frames across all groups
            global_frame_count = opening_screen_frames

            # Process each group — opening/closing only replace first/last *image*, not whole groups
            for group_idx, group_data in enumerate(groups_data):
                if frame_progress_callback:
                    frame_progress_callback(20 + (group_idx * 6), f"Processing Group {group_idx + 1}")



                images = group_data.get('images', [])
                default_crop = group_data.get('image_crop', {'left': 0.0, 'top': 0.0, 'right': 1.0, 'bottom': 1.0})
                image_crops = group_data.get('image_crops', {})
                text_box = group_data.get('text_box') or self._default_text_box_for_slides()

                if not images:
                    continue

                transition_type = self._normalize_transition(settings.get('transition', 'crossfade'))
                transition_duration = settings.get('transition_duration', 0.5)
                transition_frames = (
                    0 if transition_type == 'none'
                    else max(1, math.ceil(transition_duration * fps))
                )
                print(f"DEBUG: Transition: {transition_type}, duration: {transition_duration}s, frames: {transition_frames}")
                text_display_mode = settings.get('text_display', 'show_all')

                group_slides = self._build_group_slides(
                    group_data, group_idx, width, height, images, default_crop, image_crops, text_box
                )
                if not group_slides:
                    print(f"Warning: No valid images found for group {group_idx + 1}")
                    continue

                print(f"DEBUG: Group {group_idx + 1} - {len(group_slides)} slides")

                group_frame_count = 0

                def slide_time(frame_offset):
                    """Time within the current slide (required for highlight/progressive text)."""
                    return frame_offset / fps

                # Legacy group-level audio check when no per-image overlays
                if not group_data.get('image_overlays') and group_data.get('text', '').strip():
                    audio_path = os.path.join("output", f"audio_group_{group_idx}.wav")
                    if not os.path.exists(audio_path):
                        raise FileNotFoundError(f"Audio file not found: {audio_path}")

                for img_idx, slide in enumerate(group_slides):
                    if self._slide_is_skipped(
                        img_idx, group_idx, group_slides, groups_data,
                        per_image_mode, add_opening_screen, add_closing_screen,
                    ):
                        continue

                    slide_audio = self._slide_audio_path(group_idx, img_idx)
                    if slide_audio:
                        voice_duration = self._read_wav_duration(slide_audio)
                        self.audio_files.append((slide_audio, voice_duration))
                    elif not group_data.get('image_overlays') and group_data.get('text', '').strip():
                        legacy_audio = self._slide_audio_path(group_idx, None)
                        voice_duration = slide['duration']
                        if legacy_audio and not any(a[0] == legacy_audio for a in self.audio_files):
                            self.audio_files.append((legacy_audio, voice_duration))
                    else:
                        voice_duration = slide['duration']

                    img_resized = slide['frame']
                    current_image_frames = self._duration_to_frames(voice_duration, fps)

                    if frame_progress_callback:
                        frame_progress_callback(20 + (group_idx * 6) + (img_idx * 2), f"Processing Group {group_idx + 1} image {img_idx + 1}")
                    
                    slide_texts = slide.get('texts', [slide.get('text', '') or ''])
                    slide_text = " | ".join(t for t in slide_texts if t.strip()) or ''
                    preview = slide_text[:40] + ('...' if len(slide_text) > 40 else '')
                    print(
                        f"DEBUG: Image {img_idx + 1}/{len(group_slides)} - "
                        f"{current_image_frames} frames ({voice_duration:.2f}s), text='{preview}'"
                    )
                    
                    cached_render_key = None
                    cached_output_frame = None
                    for frame_idx in range(current_image_frames):
                        if frame_idx % 30 == 0 and frame_progress_callback:
                            progress_percent = 80 + (group_idx * 2) + (img_idx * 1) + (frame_idx / current_image_frames)
                            frame_progress_callback(int(progress_percent), f"Processing Group {group_idx + 1} image {img_idx + 1}")

                        current_time = slide_time(frame_idx)
                        render_key = self._slide_render_key(slide, text_display_mode, current_time, voice_duration)
                        if render_key is not None and render_key == cached_render_key and cached_output_frame is not None:
                            out.write(cached_output_frame)
                            continue

                        frame = self._overlay_frame(
                            img_resized.copy(), slide, width, height, text_display_mode, current_time, voice_duration
                        )
                        if render_key is not None:
                            cached_render_key = render_key
                            cached_output_frame = frame
                        out.write(frame)
                    
                    group_frame_count += current_image_frames
                    
                    next_idx = self._next_slide_index(
                        img_idx, group_idx, group_slides, groups_data,
                        per_image_mode, add_opening_screen, add_closing_screen,
                    )
                    if next_idx is not None and transition_frames > 0:
                        self.audio_files.append((SILENCE_MARKER, transition_duration))
                        print(
                            f"DEBUG: Adding {transition_type} transition between images "
                            f"{img_idx + 1} and {next_idx + 1} ({transition_frames} frames, {transition_duration:.2f}s)"
                        )
                        
                        # Ensure minimum transition duration for visibility
                        if transition_frames < 5:  # Less than 5 frames at 30fps = 0.17s
                            print(f"DEBUG: Transition too short ({transition_frames} frames), increasing to minimum 5 frames")
                            transition_frames = 5
                        
                        next_slide = group_slides[next_idx]
                        next_img = next_slide['frame']
                        
                        current_frame = img_resized.copy()
                        current_time = slide_time(current_image_frames)
                        current_frame = self._overlay_frame(
                            current_frame, slide, width, height, text_display_mode, current_time, voice_duration
                        )
                        
                        dissolve_key = group_idx * 1000 + img_idx
                        for trans_idx in range(transition_frames):
                            frame_progress = (trans_idx + 1) / transition_frames

                            if transition_type in ('crossfade', 'fade'):
                                alpha = frame_progress
                                next_frame = next_img.copy()
                                next_time = slide_time(trans_idx)
                                next_frame = self._overlay_frame(
                                    next_frame, next_slide, width, height, text_display_mode,
                                    next_time, next_slide['duration'],
                                )
                                if transition_type == 'fade':
                                    if frame_progress < 0.5:
                                        fade_alpha = 1.0 - (frame_progress * 2)
                                        black_frame = np.zeros((height, width, 3), dtype=np.uint8)
                                        transition_frame = cv2.addWeighted(current_frame, fade_alpha, black_frame, 1 - fade_alpha, 0)
                                    else:
                                        fade_alpha = (frame_progress - 0.5) * 2
                                        black_frame = np.zeros((height, width, 3), dtype=np.uint8)
                                        transition_frame = cv2.addWeighted(black_frame, 1 - fade_alpha, next_frame, fade_alpha, 0)
                                else:
                                    transition_frame = cv2.addWeighted(current_frame, 1 - alpha, next_frame, alpha, 0)
                            else:
                                base = self._build_transition_image(
                                    transition_type, img_resized, next_img, frame_progress,
                                    width, height, dissolve_key=dissolve_key,
                                )
                                overlay_slide = next_slide if transition_type in ('zoom_in', 'zoom_out', 'blur') and frame_progress >= 0.5 else slide
                                overlay_duration = next_slide['duration'] if overlay_slide is next_slide else voice_duration
                                overlay_time = slide_time(trans_idx if overlay_slide is next_slide else current_image_frames + trans_idx)
                                transition_frame = self._overlay_frame(
                                    base, overlay_slide, width, height, text_display_mode,
                                    overlay_time, overlay_duration,
                                )

                            out.write(transition_frame)
                        
                        # Update frame count for transition frames
                        group_frame_count += transition_frames
                
                # Update global frame count after processing this group
                global_frame_count += group_frame_count
                print(f"DEBUG: Group {group_idx + 1} completed. Added {group_frame_count} frames. Global total: {global_frame_count}")

            if add_closing_screen and last_image_path and not per_image_mode:
                print("DEBUG: Closing screen enabled: True")
                if frame_progress_callback:
                    frame_progress_callback(135, "Creating closing screen...")
                
                last_group_idx = len(groups_data) - 1
                last_img_idx = max(0, len(groups_data[-1].get('images', [])) - 1)
                last_group_audio_path = self._slide_audio_path(last_group_idx, last_img_idx)
                if not last_group_audio_path:
                    print("DEBUG: Warning: Last slide audio not found for closing screen")
                
                self.create_closing_screen(last_image_path, closing_text, closing_duration, width, height, fps, out, 
                                        last_group_font, last_group_font_size, last_group_line_spacing, last_group_audio_path)

            # Release video writer
            out.release()

            # Add audio to the video if we have audio files
            skip_audio_mux = bool(settings.get('skip_audio_mux', False))
            print(f"DEBUG: Audio files list: {self.audio_files if hasattr(self, 'audio_files') else 'No audio_files attribute'}")
            if skip_audio_mux:
                print("DEBUG: skip_audio_mux enabled — video exported without baked-in audio")
            elif hasattr(self, 'audio_files') and self.audio_files:
                try:
                    print(f"DEBUG: Adding audio to video... Found {len(self.audio_files)} audio files")
                    self._add_audio_to_video(output_path)
                    print("DEBUG: Audio added successfully!")
                except Exception as e:
                    print(f"DEBUG: Failed to add audio: {e}")
                    import traceback
                    print(f"DEBUG: Audio error traceback: {traceback.format_exc()}")
            else:
                print("DEBUG: No audio files to add to video")

            print(f"Video created successfully: {output_path}")
            return output_path

        except Exception as e:
            print(f"Error creating video: {e}")
            raise

    def _read_wav_duration(self, audio_path: str) -> float:
        if not os.path.exists(audio_path):
            return 3.0
        try:
            if audio_path.lower().endswith('.wav'):
                with wave.open(audio_path, 'rb') as wf:
                    rate = wf.getframerate() or 1
                    return wf.getnframes() / rate
            if MUTAGEN_AVAILABLE and audio_path.lower().endswith('.mp3'):
                return MP3(audio_path).info.length
            if MOVIEPY_AVAILABLE:
                clip = AudioFileClip(audio_path)
                duration = clip.duration
                clip.close()
                return duration
        except Exception:
            pass
        return 3.0

    def _duration_to_frames(self, duration: float, fps: int) -> int:
        return max(1, math.ceil(max(0.1, duration) * fps))

    def _groups_use_per_image(self, groups_data) -> bool:
        return any(bool(g.get('image_overlays')) for g in groups_data)

    def _slide_is_skipped(
        self, img_idx, group_idx, group_slides, groups_data,
        per_image_mode, add_opening_screen, add_closing_screen,
    ) -> bool:
        if per_image_mode:
            return False
        if add_opening_screen and group_idx == 0 and img_idx == 0:
            print("DEBUG: Skipping image 1 in group 1 (shown in opening screen)")
            return True
        if add_closing_screen and group_idx == len(groups_data) - 1 and img_idx == len(group_slides) - 1:
            print(f"DEBUG: Skipping image {img_idx + 1} in group {group_idx + 1} (shown in closing screen)")
            return True
        return False

    def _next_slide_index(
        self, img_idx, group_idx, group_slides, groups_data,
        per_image_mode, add_opening_screen, add_closing_screen,
    ) -> int | None:
        for j in range(img_idx + 1, len(group_slides)):
            if not self._slide_is_skipped(
                j, group_idx, group_slides, groups_data,
                per_image_mode, add_opening_screen, add_closing_screen,
            ):
                return j
        return None

    def _normalize_transition(self, transition: str) -> str:
        """Map UI transition names (e.g. 'Slide Up') to internal effect keys."""
        key = (transition or 'crossfade').strip().lower().replace('_', ' ')
        aliases = {
            'none': 'none',
            'crossfade': 'crossfade',
            'dissolve': 'dissolve',
            'fade in/out': 'fade',
            'fade': 'fade',
            'zoom in': 'zoom_in',
            'zoom out': 'zoom_out',
            'slide': 'slide_left',
            'slide left': 'slide_left',
            'slide right': 'slide_right',
            'slide up': 'slide_up',
            'slide down': 'slide_down',
            'wipe left': 'wipe_left',
            'wipe right': 'wipe_right',
            'wipe up': 'wipe_up',
            'wipe down': 'wipe_down',
            'blur transition': 'blur',
            'blur': 'blur',
        }
        return aliases.get(key, key)

    def _build_transition_image(
        self, transition_type, current_img, next_img, progress, width, height, dissolve_key=0,
    ):
        """Compose transition frame from two full-size slide images (no text overlay)."""
        progress = min(1.0, max(0.0, progress))

        if transition_type == 'crossfade':
            return cv2.addWeighted(current_img, 1 - progress, next_img, progress, 0)

        if transition_type == 'fade':
            if progress < 0.5:
                alpha = 1.0 - (progress * 2)
                black = np.zeros((height, width, 3), dtype=np.uint8)
                return cv2.addWeighted(current_img, alpha, black, 1 - alpha, 0)
            alpha = (progress - 0.5) * 2
            black = np.zeros((height, width, 3), dtype=np.uint8)
            return cv2.addWeighted(black, 1 - alpha, next_img, alpha, 0)

        if transition_type == 'dissolve':
            rng = np.random.default_rng(dissolve_key)
            mask = rng.random((height, width)) < progress
            return np.where(mask[:, :, np.newaxis], next_img, current_img)

        if transition_type == 'zoom_in':
            scale = 1.0 + (progress * 0.5)
            sw, sh = int(width * scale), int(height * scale)
            scaled = cv2.resize(next_img, (sw, sh), interpolation=cv2.INTER_LANCZOS4)
            sx = max(0, (sw - width) // 2)
            sy = max(0, (sh - height) // 2)
            return scaled[sy:sy + height, sx:sx + width]

        if transition_type == 'zoom_out':
            scale = 1.5 - (progress * 0.5)
            sw, sh = int(width * scale), int(height * scale)
            scaled = cv2.resize(next_img, (sw, sh), interpolation=cv2.INTER_LANCZOS4)
            sx = max(0, (sw - width) // 2)
            sy = max(0, (sh - height) // 2)
            return scaled[sy:sy + height, sx:sx + width]

        if transition_type == 'blur':
            kernel = max(3, int(progress * 20) * 2 + 1)
            if progress < 0.5:
                return cv2.GaussianBlur(current_img, (kernel, kernel), 0)
            return cv2.GaussianBlur(next_img, (kernel, kernel), 0)

        frame = np.zeros((height, width, 3), dtype=np.uint8)

        if transition_type == 'slide_left':
            offset = int(progress * width)
            if offset < width:
                frame[:, 0:width - offset] = current_img[:, offset:]
            if offset > 0:
                frame[:, width - offset:width] = next_img[:, :offset]
            return frame

        if transition_type == 'slide_right':
            offset = int(progress * width)
            if offset < width:
                frame[:, offset:width] = current_img[:, :width - offset]
            if offset > 0:
                frame[:, 0:offset] = next_img[:, width - offset:]
            return frame

        if transition_type == 'slide_up':
            offset = int(progress * height)
            if offset < height:
                frame[0:height - offset, :] = current_img[offset:, :]
            if offset > 0:
                frame[height - offset:height, :] = next_img[:offset, :]
            return frame

        if transition_type == 'slide_down':
            offset = int(progress * height)
            if offset < height:
                frame[offset:height, :] = current_img[:height - offset, :]
            if offset > 0:
                frame[0:offset, :] = next_img[height - offset:, :]
            return frame

        if transition_type == 'wipe_left':
            wipe = int(progress * width)
            if wipe < width:
                frame[:, 0:width - wipe] = current_img[:, wipe:]
            if wipe > 0:
                frame[:, width - wipe:width] = next_img[:, :wipe]
            return frame

        if transition_type == 'wipe_right':
            wipe = int(progress * width)
            if wipe < width:
                frame[:, wipe:width] = current_img[:, :width - wipe]
            if wipe > 0:
                frame[:, 0:wipe] = next_img[:, width - wipe:]
            return frame

        if transition_type == 'wipe_up':
            wipe = int(progress * height)
            if wipe < height:
                frame[0:height - wipe, :] = current_img[wipe:, :]
            if wipe > 0:
                frame[height - wipe:height, :] = next_img[:wipe, :]
            return frame

        if transition_type == 'wipe_down':
            wipe = int(progress * height)
            if wipe < height:
                frame[wipe:height, :] = current_img[:height - wipe, :]
            if wipe > 0:
                frame[0:wipe, :] = next_img[height - wipe:, :]
            return frame

        return cv2.addWeighted(current_img, 1 - progress, next_img, progress, 0)

    def _silence_wav_path(self, duration: float) -> str:
        duration = max(0.05, duration)
        path = os.path.join(self.temp_dir, f"silence_{duration:.3f}.wav")
        if os.path.exists(path) and os.path.getsize(path) > 0:
            return path
        sample_rate = 44100
        nframes = int(sample_rate * duration)
        with wave.open(path, 'w') as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(sample_rate)
            wf.writeframes(b'\x00\x00' * nframes)
        return path

    def _slide_audio_path(self, group_idx: int, img_idx: int | None = None) -> str | None:
        """Resolve per-image voice audio for export (current group slides only)."""
        from slide_audio import slide_export_audio_path, _slide_has_export_voice, resolve_audio_path, wav_folder_for_group_data

        group_data = {}
        if hasattr(self, "_groups_data") and 0 <= group_idx < len(self._groups_data):
            group_data = self._groups_data[group_idx]
        if img_idx is not None:
            return slide_export_audio_path(group_data, group_idx, img_idx)
        wav_folder, audio_idx = wav_folder_for_group_data(group_data, group_idx)
        if wav_folder and _slide_has_export_voice(group_data, 0):
            return resolve_audio_path(
                os.path.join(wav_folder, f"audio_group_{audio_idx}.wav")
            )
        return None

    def _slide_caption_text(self, group_data: dict, img_idx: int) -> str:
        """Caption text for one slide."""
        overlays = group_data.get('image_overlays', {})
        images = group_data.get('images', [])
        if overlays and 0 <= img_idx < len(images):
            ov = overlays.get(images[img_idx], {})
            from slide_text_layout import normalize_texts_boxes

            texts, _ = normalize_texts_boxes(ov)
            caption = (texts[0] or '').strip()
            if caption:
                return caption
        if img_idx == 0:
            return (group_data.get('text', '') or '').strip()
        return ''

    def _normalize_slide_texts_boxes(self, data, text_box_default):
        from slide_text_layout import normalize_texts_boxes

        payload = dict(data)
        defaults = self._default_text_boxes_for_slides()
        if text_box_default and not payload.get('text_box') and not payload.get('text_boxes'):
            payload['text_box'] = text_box_default
        return normalize_texts_boxes(payload, defaults)

    def _slide_has_text(self, meta) -> bool:
        texts = meta.get('texts', [meta.get('text', '')])
        return any(t.strip() for t in texts)

    def _slide_overlay_defaults(self, group_data, img_path, img_idx, image_crops, default_crop, text_box_default):
        base = {
            'font_name': group_data.get('font', 'Arial'),
            'font_size': group_data.get('font_size', 80),
            'line_spacing': group_data.get('line_spacing', 1.2),
            'font_bold': group_data.get('font_bold', True),
            'image_crop': image_crops.get(img_path, default_crop),
        }
        overlays = group_data.get('image_overlays', {})
        if img_path in overlays:
            ov = overlays[img_path]
            texts, boxes = self._normalize_slide_texts_boxes(ov, text_box_default)
            return {
                **base,
                'texts': texts,
                'text_boxes': boxes,
                'text': texts[0],
                'text_box': boxes[0],
                'dual_caption': ov.get('dual_caption', bool((texts[1] or '').strip())),
                'word_timings': list(ov.get('word_timings') or []),
                'voice_transcript': (ov.get('voice_transcript') or '').strip(),
                'font_name': ov.get('font', base['font_name']),
                'font_size': ov.get('font_size', base['font_size']),
                'line_spacing': ov.get('line_spacing', base['line_spacing']),
                'font_bold': ov.get('font_bold', base['font_bold']),
                'text_align': ov.get('text_align', group_data.get('text_align', 'center')),
                'text_color': ov.get('text_color', group_data.get('text_color', '#FFFFFF')),
                'image_crop': ov.get('image_crop', base['image_crop']),
            }
        legacy_text = group_data.get('text', '') if img_idx == 0 else ''
        texts, boxes = self._normalize_slide_texts_boxes({'text': legacy_text, 'text_box': text_box_default}, text_box_default)
        return {
            **base,
            'texts': texts,
            'text_boxes': boxes,
            'text': texts[0],
            'text_box': boxes[0],
            'text_align': group_data.get('text_align', 'center'),
            'text_color': group_data.get('text_color', '#FFFFFF'),
        }

    def _build_group_slides(self, group_data, group_idx, width, height, images, default_crop, image_crops, text_box_default):
        overlays = group_data.get('image_overlays', {})
        use_per_image = bool(overlays)
        slides = []
        for img_idx, img_path in enumerate(images):
            if not os.path.exists(img_path):
                print(f"Warning: Image not found: {img_path}")
                continue
            img = cv2.imread(img_path)
            if img is None:
                print(f"Warning: Failed to load image: {img_path}")
                continue
            meta = self._slide_overlay_defaults(
                group_data, img_path, img_idx, image_crops, default_crop, text_box_default
            )
            from slide_audio import slide_export_audio_path

            per_audio = slide_export_audio_path(group_data, group_idx, img_idx)
            if use_per_image and per_audio:
                duration = self._read_wav_duration(per_audio)
            elif use_per_image:
                duration = 3.0 if self._slide_has_text(meta) else 2.0
            else:
                duration = 3.0 if self._slide_has_text(meta) else 2.0
            frame = self._layout_slide_frame(img, meta['image_crop'], width, height)
            slides.append({**meta, 'frame': frame, 'duration': duration})
        return slides

    def _layout_slide_frame(self, img, crop, width, height):
        """Place cropped image on the export frame (portrait: full-frame fill)."""
        return self._crop_fill_image(img, crop, width, height)

    def _default_text_boxes_for_slides(self) -> list[dict]:
        from slide_text_layout import default_text_boxes
        return default_text_boxes()

    def _default_text_box_for_slides(self) -> dict:
        return self._default_text_boxes_for_slides()[0]

    def _slide_has_caption(self, slide) -> bool:
        texts = slide.get('texts', [slide.get('text', '')])
        return any(t and str(t).strip() for t in texts)

    def _slide_effective_text_mode(self, slide, settings_mode, voice_duration) -> str:
        """Match preview: highlight captions on slides with voice recordings."""
        mode = (settings_mode or 'show_all').lower()
        if mode in ('progressive', 'frame_progressive'):
            return 'frame_progressive' if mode == 'frame_progressive' else mode
        if mode == 'highlight':
            return 'highlight'
        if voice_duration > 0 and self._slide_has_caption(slide):
            return 'highlight'
        return mode

    def _slide_render_key(self, slide, text_display_mode, current_time, voice_duration):
        """Cache key for frames where text overlay is unchanged."""
        effective_mode = self._slide_effective_text_mode(slide, text_display_mode, voice_duration)
        if effective_mode == 'show_all':
            return 'static'
        if effective_mode == 'highlight':
            texts = slide.get('texts', [slide.get('text', '')])
            dual = slide.get('dual_caption') and len(texts) > 1 and bool((texts[1] or '').strip())
            if dual:
                from caption_playback import dual_caption_state_at_time

                combined = " ".join(str(t).strip() for t in texts if t and str(t).strip())
                original = slide.get('voice_transcript') or combined
                return dual_caption_state_at_time(
                    current_time,
                    voice_duration,
                    texts,
                    slide.get('word_timings', []),
                    original,
                )
            from caption_playback import highlight_index_at_time

            return tuple(
                highlight_index_at_time(
                    current_time,
                    voice_duration,
                    slide.get('word_timings', []),
                    slide.get('voice_transcript') or str(t),
                    str(t),
                )
                for t in texts if t and str(t).strip()
            )
        return None

    def _overlay_frame(self, frame, slide, width, height, text_display_mode, current_time, voice_duration):
        from caption_playback import dual_caption_state_at_time, highlight_index_at_time

        texts = slide.get('texts', [slide.get('text', '')])
        boxes = slide.get('text_boxes', [slide.get('text_box')])
        effective_mode = self._slide_effective_text_mode(slide, text_display_mode, voice_duration)
        dual_states = None
        dual = slide.get('dual_caption') and len(texts) > 1 and bool((texts[1] or '').strip())
        if dual and effective_mode == 'highlight':
            combined = " ".join(str(t).strip() for t in texts if t and str(t).strip())
            original = slide.get('voice_transcript') or combined
            dual_states = dual_caption_state_at_time(
                current_time,
                voice_duration,
                texts,
                slide.get('word_timings', []),
                original,
            )
        for i, (text, box) in enumerate(zip(texts, boxes)):
            if not text or not str(text).strip():
                continue
            forced_highlight = None
            if dual_states is not None:
                visible, highlight_idx = dual_states[i] if i < len(dual_states) else (True, -1)
                if not visible:
                    continue
                forced_highlight = highlight_idx
            elif effective_mode == 'highlight':
                forced_highlight = highlight_index_at_time(
                    current_time,
                    voice_duration,
                    slide.get('word_timings', []),
                    slide.get('voice_transcript') or text,
                    text,
                )
            frame = self._add_text_overlay(
                frame,
                text,
                slide['font_name'],
                slide['font_size'],
                slide['line_spacing'],
                width,
                height,
                height,
                effective_mode,
                current_time,
                voice_duration,
                text_box=box,
                font_bold=slide.get('font_bold', True),
                text_align=slide.get('text_align', 'center'),
                text_color=slide.get('text_color', '#FFFFFF'),
                forced_highlight_index=forced_highlight,
            )
        return frame

    def _crop_fill_image(self, img, crop, target_w, target_h):
        """Crop source image (normalized rect) and scale to fill full video frame."""
        h, w = img.shape[:2]
        cr = crop or {}
        left = int(max(0.0, min(1.0, cr.get('left', 0.0))) * w)
        top = int(max(0.0, min(1.0, cr.get('top', 0.0))) * h)
        right = int(max(0.0, min(1.0, cr.get('right', 1.0))) * w)
        bottom = int(max(0.0, min(1.0, cr.get('bottom', 1.0))) * h)
        right = max(right, left + 1)
        bottom = max(bottom, top + 1)
        cropped = img[top:bottom, left:right]
        return cv2.resize(cropped, (target_w, target_h), interpolation=cv2.INTER_LINEAR)

    @staticmethod
    def _parse_text_color(color):
        if isinstance(color, (list, tuple)) and len(color) >= 3:
            return tuple(int(c) for c in color[:3])
        if isinstance(color, str):
            value = color.strip().lstrip("#")
            if len(value) == 6:
                return tuple(int(value[i:i + 2], 16) for i in (0, 2, 4))
        return (255, 255, 255)

    def _text_x_for_align(self, align, box_x, box_w, text_width, padding=8):
        align = (align or "center").lower()
        if align == "left":
            return box_x + padding
        if align == "right":
            return box_x + box_w - text_width - padding
        return box_x + (box_w - text_width) // 2

    TEXT_OUTLINE_THICKNESS = 4
    TEXT_BOX_PADDING = 6

    def _load_pil_font(self, font_name, font_size, font_bold=True):
        """Load a PIL font at *font_size* (cached)."""
        font_cache_key = f"{font_name}_{font_size}_{font_bold}"
        if not hasattr(self, 'font_cache'):
            self.font_cache = {}

        if font_cache_key in self.font_cache:
            return self.font_cache[font_cache_key]

        font = None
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
            'Segoe UI': ['segoeui.ttf', 'segoeuib.ttf', 'segoeuii.ttf', 'segoeuiz.ttf'],
        }
        bold_variants = {
            'Arial': ['arialbd.ttf', 'ARIALBD.TTF'],
            'Comic Sans MS': ['comicbd.ttf'],
            'Times New Roman': ['timesbd.ttf'],
            'Verdana': ['verdanab.ttf'],
            'Tahoma': ['tahomabd.ttf'],
            'Georgia': ['georgiab.ttf'],
            'Courier New': ['courbd.ttf'],
            'Trebuchet MS': ['trebucbd.ttf'],
            'Segoe UI': ['segoeuib.ttf'],
        }

        font_files = list(font_mapping.get(font_name, []))
        if font_bold:
            font_files = bold_variants.get(font_name, []) + font_files
        else:
            bold_names = set(bold_variants.get(font_name, []))
            font_files = [f for f in font_files if f not in bold_names]

        font_files.extend([
            f"{font_name}.ttf",
            f"{font_name}.TTF",
            f"{font_name.lower()}.ttf",
            f"{font_name.lower()}.TTF",
            f"{font_name.replace(' ', '')}.ttf",
            f"{font_name.replace(' ', '').lower()}.ttf",
        ])

        for font_file in font_files:
            font_path = f"C:/Windows/Fonts/{font_file}"
            try:
                if os.path.exists(font_path):
                    font = ImageFont.truetype(font_path, font_size)
                    break
            except Exception:
                continue

        if font is None:
            font = ImageFont.load_default()

        self.font_cache[font_cache_key] = font
        return font

    def _wrapped_line_count(self, draw, text, font, max_line_width, line_spacing) -> tuple[int, int]:
        """Return (wrapped_line_count, line_height_px) for *text* inside a box."""
        wrapped_rows: list[str] = []
        for line in (text or "").split('\n'):
            if not line.strip():
                wrapped_rows.append("")
                continue
            wrapped_rows.extend(self._wrap_text(draw, line, font, max_line_width))
        bbox = draw.textbbox((0, 0), "Ay", font=font)
        line_height = max(1, int((bbox[3] - bbox[1]) * line_spacing))
        return max(1, len(wrapped_rows)), line_height

    def _fitted_font_size_for_box(
        self, draw, text, box_inner_w, box_inner_h, font_name, font_size, line_spacing,
        video_width, font_bold=True,
    ) -> int:
        """Shrink font until wrapped caption lines fit — mirrors slide preview."""
        from slide_text_layout import PREVIEW_REF_W

        pad = self.TEXT_BOX_PADDING
        inner_w = max(1, int(box_inner_w) - pad * 2)
        inner_h = max(1, int(box_inner_h) - pad * 2)
        scaled_base = max(8, int(round(font_size * video_width / PREVIEW_REF_W)))
        size = scaled_base
        while size >= 8:
            font = self._load_pil_font(font_name, size, font_bold)
            line_count, line_height = self._wrapped_line_count(
                draw, text, font, inner_w, line_spacing,
            )
            if line_count * line_height <= inner_h:
                return size
            size -= 1
        return 8

    def _draw_text_outline(self, draw, x, y, text, font, outline_color, thickness=None):
        thickness = thickness or self.TEXT_OUTLINE_THICKNESS
        for dx in range(-thickness, thickness + 1):
            for dy in range(-thickness, thickness + 1):
                if dx or dy:
                    draw.text((x + dx, y + dy), text, fill=outline_color, font=font)

    def _draw_word_glow(self, draw, x, y, word, font, is_current=False, base_fill=(255, 255, 255)):
        """Draw highlighted word — matches preview voice playback styling."""
        if is_current:
            fill_color = (255, 230, 80)
        else:
            fill_color = tuple(int(c * 0.72) for c in base_fill[:3])
        self._draw_text_outline(draw, x, y, word, font, (0, 0, 0))
        draw.text((x, y), word, fill=fill_color, font=font)

    def _draw_wrapped_line_words(
        self, draw, wrapped_line, text_x, current_y, font, text_display_mode,
        highlight_word_index, word_counter, outline_color, fill_color,
    ) -> int:
        """Draw one wrapped line word-by-word; returns updated global word index."""
        words = wrapped_line.split()
        if not words:
            self._draw_text_outline(draw, text_x, current_y, wrapped_line, font, outline_color)
            draw.text((text_x, current_y), wrapped_line, fill=fill_color, font=font)
            return word_counter

        for word_idx, word in enumerate(words):
            if word_idx == 0:
                word_x = text_x
            else:
                preceding = ' '.join(words[:word_idx]) + ' '
                word_x = text_x + draw.textlength(preceding, font=font)

            idx = word_counter
            word_counter += 1

            if (
                text_display_mode == 'highlight'
                and highlight_word_index >= 0
                and idx <= highlight_word_index
            ):
                self._draw_word_glow(
                    draw, word_x, current_y, word, font,
                    is_current=(idx == highlight_word_index),
                    base_fill=fill_color,
                )
            else:
                self._draw_text_outline(draw, word_x, current_y, word, font, outline_color)
                draw.text((word_x, current_y), word, fill=fill_color, font=font)

        return word_counter

    def _add_text_overlay(self, frame, text, font_name, font_size, line_spacing, width, height, image_height, 
                         text_display_mode='show_all', current_time=0, total_duration=0, text_box=None, font_bold=True,
                         text_align='center', text_color='#FFFFFF', forced_highlight_index=None):
        """Add text overlay to a frame with different display modes"""
        # Convert to PIL for text overlay
        frame_pil = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
        draw = ImageDraw.Draw(frame_pil)

        from slide_text_layout import PREVIEW_REF_W

        scaled_font_size = max(8, int(round(font_size * width / PREVIEW_REF_W)))

        if text_box:
            box_x = int(text_box.get('x', 0.05) * width)
            box_y = int(text_box.get('y', 0.68) * height)
            box_w = max(40, int(text_box.get('w', 0.9) * width))
            box_h = max(40, int(text_box.get('h', 0.28) * height))
            fitted_size = self._fitted_font_size_for_box(
                draw, text, box_w, box_h, font_name, font_size, line_spacing, width, font_bold,
            )
            font = self._load_pil_font(font_name, fitted_size, font_bold)
            lines = text.split('\n') if text else []
            if not lines:
                lines = [text] if text else []
            if text_display_mode == 'frame_progressive':
                lines = self._get_frame_progressive_text(text, current_time, total_duration)
            highlight_word_index = (
                forced_highlight_index
                if text_display_mode == 'highlight' and forced_highlight_index is not None
                else -1
            )
            pad = self.TEXT_BOX_PADDING
            inner_w = max(1, box_w - pad * 2)
            bbox = draw.textbbox((0, 0), "Ay", font=font)
            line_height = max(1, int((bbox[3] - bbox[1]) * line_spacing))
            wrapped_rows: list[str] = []
            for line in lines:
                if not line.strip():
                    wrapped_rows.append("")
                    continue
                wrapped_rows.extend(self._wrap_text(draw, line, font, inner_w))
            total_text_h = len(wrapped_rows) * line_height
            current_y = box_y + max(pad, (box_h - total_text_h) // 2)
            outline_color = (0, 0, 0)
            fill_color = self._parse_text_color(text_color)
            word_counter = 0
            for wrapped in wrapped_rows:
                if not wrapped:
                    current_y += line_height
                    continue
                if current_y + line_height > box_y + box_h - pad:
                    break
                bbox = draw.textbbox((0, 0), wrapped, font=font)
                tw = bbox[2] - bbox[0]
                tx = self._text_x_for_align(text_align, box_x, box_w, tw, padding=pad)
                if text_display_mode == 'highlight' and highlight_word_index >= 0:
                    word_counter = self._draw_wrapped_line_words(
                        draw, wrapped, tx, current_y, font, text_display_mode,
                        highlight_word_index, word_counter, outline_color, fill_color,
                    )
                else:
                    self._draw_text_outline(draw, tx, current_y, wrapped, font, outline_color)
                    draw.text((tx, current_y), wrapped, fill=fill_color, font=font)
                current_y += line_height
            return cv2.cvtColor(np.array(frame_pil), cv2.COLOR_RGB2BGR)

        font = self._load_pil_font(font_name, scaled_font_size, font_bold)

        # Legacy: text in bottom half of video
        text_area_y = image_height
        text_area_height = height - text_area_y

        lines = text.split('\n')
        if not lines:
            lines = [text]

        # Calculate line height using the scaled font size
        line_height = int(scaled_font_size * line_spacing)
        
        # Handle different text display modes
        if text_display_mode == 'frame_progressive':
            # Progressive mode: show words as they are being read
            lines = self._get_frame_progressive_text(text, current_time, total_duration)
            print(f"DEBUG: Using frame_progressive mode - showing {len(lines)} lines")
        elif text_display_mode == 'highlight':
            lines = text.split('\n')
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
        
        highlight_word_index = (
            self._get_current_word_index(text, current_time, total_duration)
            if text_display_mode == 'highlight' else -1
        )

        # Draw each line of text with proper positioning
        current_y = text_start_y
        word_counter = 0
        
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

                    outline_color = (0, 0, 0)
                    fill_color = (255, 255, 255)

                    if text_display_mode == 'highlight':
                        word_counter = self._draw_wrapped_line_words(
                            draw, wrapped_line, text_x, current_y, font, text_display_mode,
                            highlight_word_index, word_counter, outline_color, fill_color,
                        )
                    else:
                        self._draw_text_outline(draw, text_x, current_y, wrapped_line, font, outline_color)
                        draw.text((text_x, current_y), wrapped_line, fill=fill_color, font=font)
                    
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
    
    def _get_line_and_word_position(self, text, current_time, total_duration):
        """Get which line and word within that line should be highlighted (line-by-line progression)"""
        if total_duration <= 0:
            return -1, -1
        
        # Calculate overall progress
        frame_progress = current_time / total_duration
        frame_progress = min(1.0, max(0.0, frame_progress))
        
        # Split text into lines
        lines = text.split('\n')
        if not lines:
            return -1, -1
        
        # Calculate total words and words per line
        total_words = 0
        words_per_line = []
        for line in lines:
            words_in_line = len(line.split())
            words_per_line.append(words_in_line)
            total_words += words_in_line
        
        if total_words == 0:
            return -1, -1
        
        # Calculate which word should be highlighted
        target_word_index = int(total_words * frame_progress)
        target_word_index = min(total_words - 1, max(0, target_word_index))
        
        # Find which line contains this word
        current_word_count = 0
        for line_idx, words_in_line in enumerate(words_per_line):
            if current_word_count + words_in_line > target_word_index:
                # This line contains the target word
                word_in_line = target_word_index - current_word_count
                return line_idx, word_in_line
            current_word_count += words_in_line
        
        # If we get here, return the last line and word
        return len(lines) - 1, words_per_line[-1] - 1 if words_per_line[-1] > 0 else 0
    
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
    
    def cleanup(self):
        """Clean up temporary files"""
        try:
            import shutil
            shutil.rmtree(self.temp_dir, ignore_errors=True)
        except:
            pass
    
    def _close_moviepy_clip(self, clip) -> None:
        if clip is None:
            return
        try:
            clip.close()
        except Exception:
            pass

    def _add_audio_to_video(self, video_path):
        """Add audio to the video using moviepy"""
        if not MOVIEPY_AVAILABLE:
            print("DEBUG: moviepy not available, skipping audio addition")
            return

        import gc
        import time
        import uuid

        from audio_enhance import prepare_audio_clip_for_video_export

        video = None
        final_audio = None
        video_with_audio = None
        audio_clips = []
        temp_output = os.path.join(self.temp_dir, f"mux_{uuid.uuid4().hex}.mp4")
        mux_ok = False

        try:
            video = VideoFileClip(video_path)

            voice_settings = getattr(self, "_voice_enhancement", None)
            for audio_file, duration in self.audio_files:
                if audio_file == SILENCE_MARKER:
                    silence_path = self._silence_wav_path(duration or 0.1)
                    if os.path.exists(silence_path):
                        audio_clips.append(AudioFileClip(silence_path))
                elif os.path.exists(audio_file):
                    clip = AudioFileClip(audio_file)
                    audio_clips.append(
                        prepare_audio_clip_for_video_export(clip, audio_file, voice_settings)
                    )

            if not audio_clips:
                print("DEBUG: No audio clips to add")
                return

            final_audio = concatenate_audioclips(audio_clips)
            video_with_audio = video
            video_with_audio.audio = final_audio

            from video_formats import get_encoding_crf, get_encoding_preset
            quality = getattr(self, '_output_quality', 'medium')
            crf = get_encoding_crf(quality)
            preset = get_encoding_preset(quality)
            video_with_audio.write_videofile(
                temp_output,
                codec='libx264',
                audio_codec='aac',
                ffmpeg_params=['-crf', str(crf), '-preset', preset],
                threads=4,
                logger=None,
            )

            for clip in [video_with_audio, video, final_audio, *audio_clips]:
                self._close_moviepy_clip(clip)
            video = final_audio = video_with_audio = None
            audio_clips.clear()
            gc.collect()
            time.sleep(0.25)

            last_err = None
            for attempt in range(20):
                try:
                    os.replace(temp_output, video_path)
                    mux_ok = True
                    last_err = None
                    break
                except OSError as err:
                    last_err = err
                    time.sleep(0.15)
            if last_err is not None:
                raise last_err

            print(f"DEBUG: Audio successfully added to video: {video_path}")

        except Exception as e:
            print(f"DEBUG: Error adding audio to video: {e}")
            raise
        finally:
            for clip in [video_with_audio, video, final_audio, *audio_clips]:
                self._close_moviepy_clip(clip)
            if not mux_ok and os.path.exists(temp_output):
                try:
                    os.remove(temp_output)
                except OSError:
                    pass
