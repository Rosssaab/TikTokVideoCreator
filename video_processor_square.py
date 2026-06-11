"""
Square Format Video Processor (Instagram 1:1)
Handles video generation specifically for square format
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

class SquareVideoProcessor:
    """Handles video generation and processing for square format (1:1)"""
    
    def __init__(self):
        self.temp_dir = tempfile.mkdtemp()
        print(f"DEBUG: Temporary directory created at: {self.temp_dir}")
        self.output_dir = "output"
        os.makedirs(self.output_dir, exist_ok=True)

    def create_video(self, groups_data, settings, output_path=None, frame_progress_callback=None):
        """Create square format video with scrolling text at bottom"""
        try:
            # Validate inputs
            if not groups_data:
                raise ValueError("No groups data provided")

            from video_formats import resolve_output_dimensions, normalize_output_quality

            format_name = settings.get('format', 'Instagram Square (1:1)')
            self._output_quality = normalize_output_quality(settings.get('quality', 'medium'))
            width, height = resolve_output_dimensions(format_name, self._output_quality)
            fps = settings.get('fps', 30)
            print(f"DEBUG: Square output: {width}x{height}, quality={self._output_quality}")
            style = settings.get('style', 'standard')
            transition = settings.get('transition', 'crossfade')
            output_format = settings.get('output_format', 'mp4')
            output_folder = settings.get('output_folder', 'output')

            # Ensure output directory exists
            os.makedirs(output_folder, exist_ok=True)

            # Generate output filename
            if output_path is None:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                output_filename = f"square_video_{timestamp}.{output_format}"
                output_path = os.path.join(output_folder, output_filename)

            # Initialize audio files list for later audio addition
            self.audio_files = []
            self._voice_enhancement = settings.get("voice_enhancement")

            # Create video writer
            fourcc = cv2.VideoWriter_fourcc(*'mp4v')
            out = cv2.VideoWriter(output_path, fourcc, fps, (width, height))
            
            if not out.isOpened():
                raise ValueError("Failed to create video writer")

            print(f"DEBUG: Square layout - {width}x{height}")

            # Process each group
            for group_idx, group_data in enumerate(groups_data):
                if frame_progress_callback:
                    frame_progress_callback(20 + (group_idx * 6), f"Processing Group {group_idx + 1}")

                images = group_data.get('images', [])
                text = group_data.get('text', '')
                font_name = group_data.get('font', 'Arial')
                font_size = group_data.get('font_size', 80)
                line_spacing = group_data.get('line_spacing', 1.2)

                print(f"DEBUG: Group {group_idx + 1} - Font: {font_name}, Size: {font_size}, Spacing: {line_spacing}")

                if not images:
                    continue

                # Get audio duration for this group
                audio_path = os.path.join("output", f"audio_group_{group_idx}.wav")
                voice_duration = 3.0  # Default duration

                if os.path.exists(audio_path) and MUTAGEN_AVAILABLE:
                    try:
                        audio = WAVE(audio_path)
                        voice_duration = audio.info.length
                        print(f"DEBUG: Group {group_idx + 1} audio duration: {voice_duration:.2f}s")
                    except:
                        voice_duration = 3.0

                # Add to audio files list
                self.audio_files.append((audio_path, voice_duration))

                # Calculate frames needed
                total_frames = int(voice_duration * fps)
                frames_per_image = total_frames // len(images) if len(images) > 1 else total_frames

                # Get text display mode
                text_display_mode = settings.get('text_display', 'show_all')
                
                print(f"DEBUG: Group {group_idx + 1} - {len(images)} images, {frames_per_image} frames per image, {total_frames} total frames")
                print(f"DEBUG: Text display mode: {text_display_mode}")

                # Load font once per group for efficiency
                font = self._load_font(font_name, font_size, width, height, line_spacing, text)

                # Load and resize all images for this group
                group_images = []
                for img_path in images:
                    if not os.path.exists(img_path):
                        print(f"Warning: Image not found: {img_path}")
                        continue

                    img = cv2.imread(img_path)
                    if img is None:
                        print(f"Warning: Failed to load image: {img_path}")
                        continue

                    # Resize to square format
                    img_resized = cv2.resize(img, (width, height), interpolation=cv2.INTER_LANCZOS4)
                    group_images.append(img_resized)

                if not group_images:
                    print(f"Warning: No valid images found for group {group_idx + 1}")
                    continue

                # Process each image in the group
                frame_count = 0
                for img_idx, img_resized in enumerate(group_images):
                    # Update progress for image processing
                    if frame_progress_callback:
                        frame_progress_callback(20 + (group_idx * 6) + (img_idx * 2), f"Processing Group {group_idx + 1} image {img_idx + 1}")
                    
                    # Calculate frames for this image
                    if img_idx == len(group_images) - 1:
                        current_image_frames = total_frames - frame_count
                    else:
                        current_image_frames = frames_per_image

                    print(f"DEBUG: Image {img_idx + 1}/{len(group_images)} - {current_image_frames} frames")

                    # Create frames for this image
                    for frame_idx in range(current_image_frames):
                        # Update progress every 30 frames (about 1 second at 30fps)
                        if frame_idx % 30 == 0 and frame_progress_callback:
                            progress_percent = 80 + (group_idx * 2) + (img_idx * 1) + (frame_idx / current_image_frames)
                            frame_progress_callback(int(progress_percent), f"Processing Group {group_idx + 1} image {img_idx + 1}")
                        
                        # Create the base frame
                        frame = np.zeros((height, width, 3), dtype=np.uint8)

                        # For square format, make image shorter to leave room for text
                        # Image takes up 90% of height, text area takes 10%
                        image_height = int(height * 0.90)
                        text_area_height = height - image_height
                        
                        # Resize image to fill full width and fit the image area height
                        # Crop and resize to fill width x image_height
                        img_for_image_area = cv2.resize(img_resized, (width, image_height))
                        
                        # Place image in the upper portion of the frame (full width)
                        frame[0:image_height, 0:width] = img_for_image_area

                        # Calculate current time for text display
                        current_time = (frame_count + frame_idx) / fps
                        
                        # Add scrolling text overlay at bottom
                        frame = self._add_scrolling_text_overlay(frame, text, font, line_spacing, 
                                                               width, height, current_time, voice_duration)

                        # Write the frame
                        out.write(frame)
                    
                    frame_count += current_image_frames

                    # Add transition to next image (except for the last image)
                    if img_idx < len(group_images) - 1 and transition != 'none':
                        transition_frames = int(0.5 * fps)  # 0.5 second transition
                        print(f"DEBUG: Adding {transition} transition between images {img_idx + 1} and {img_idx + 2}")
                        
                        next_img = group_images[img_idx + 1]
                        
                        for trans_idx in range(transition_frames):
                            frame_progress = trans_idx / transition_frames
                            
                            if transition == 'crossfade':
                                # Crossfade transition
                                alpha = frame_progress
                                
                                # Create current frame with proper image sizing
                                current_frame = np.zeros((height, width, 3), dtype=np.uint8)
                                image_height = int(height * 0.90)
                                
                                # Resize current image to fill full width and fit image area height
                                current_img_resized = cv2.resize(img_resized, (width, image_height))
                                current_frame[0:image_height, 0:width] = current_img_resized
                                current_frame = self._add_scrolling_text_overlay(current_frame, text, font, line_spacing, 
                                                                               width, height, current_time, voice_duration)

                                # Create next frame with proper image sizing
                                next_frame = np.zeros((height, width, 3), dtype=np.uint8)
                                
                                # Resize next image for image area
                                next_img_aspect = next_img.shape[1] / next_img.shape[0]
                                if next_img_aspect > (target_width / target_height):
                                    next_new_width = target_width
                                    next_new_height = int(target_width / next_img_aspect)
                                else:
                                    next_new_height = target_height
                                    next_new_width = int(target_height * next_img_aspect)
                                
                                next_img_resized = cv2.resize(next_img, (next_new_width, next_new_height))
                                next_start_x = (width - next_new_width) // 2
                                next_start_y = (image_height - next_new_height) // 2
                                next_frame[next_start_y:next_start_y + next_new_height, next_start_x:next_start_x + next_new_width] = next_img_resized
                                next_frame = self._add_scrolling_text_overlay(next_frame, text, font, line_spacing, 
                                                                           width, height, current_time, voice_duration)

                                transition_frame = cv2.addWeighted(current_frame, 1 - alpha, next_frame, alpha, 0)
                            else:
                                # Default to crossfade (same logic as above)
                                alpha = frame_progress
                                
                                # Create current frame with proper image sizing
                                current_frame = np.zeros((height, width, 3), dtype=np.uint8)
                                image_height = int(height * 0.90)
                                
                                # Resize current image to fill full width and fit image area height
                                current_img_resized = cv2.resize(img_resized, (width, image_height))
                                current_frame[0:image_height, 0:width] = current_img_resized
                                current_frame = self._add_scrolling_text_overlay(current_frame, text, font, line_spacing, 
                                                                               width, height, current_time, voice_duration)

                                # Create next frame with proper image sizing
                                next_frame = np.zeros((height, width, 3), dtype=np.uint8)
                                
                                # Resize next image to fill full width and fit image area height
                                next_img_resized = cv2.resize(next_img, (width, image_height))
                                next_frame[0:image_height, 0:width] = next_img_resized
                                next_frame = self._add_scrolling_text_overlay(next_frame, text, font, line_spacing, 
                                                                           width, height, current_time, voice_duration)

                                transition_frame = cv2.addWeighted(current_frame, 1 - alpha, next_frame, alpha, 0)
                            
                            # Write transition frame
                            out.write(transition_frame)
                        
                        # Update frame count for transition frames
                        frame_count += transition_frames

            # Release video writer
            out.release()

            skip_audio_mux = bool(settings.get('skip_audio_mux', False))
            if skip_audio_mux:
                print("DEBUG: skip_audio_mux enabled — square video exported without baked-in audio")
            elif hasattr(self, 'audio_files') and self.audio_files:
                try:
                    print(f"DEBUG: Adding audio to square video... Found {len(self.audio_files)} audio files")
                    self._add_audio_to_video(output_path)
                    print("DEBUG: Audio added successfully!")
                except Exception as e:
                    print(f"DEBUG: Failed to add audio: {e}")
            else:
                print("DEBUG: No audio files to add to square video")

            print(f"Square video created successfully: {output_path}")
            return output_path

        except Exception as e:
            print(f"Error creating square video: {e}")
            raise
                
    def cleanup(self):
        """Clean up temporary files"""
        try:
            import shutil
            shutil.rmtree(self.temp_dir, ignore_errors=True)
        except:
            pass

    def _load_font(self, font_name, font_size, width, height, line_spacing, text):
        """Load and optimize font size for the given text and area"""
        base_font_size = 40
        max_font_size = 120
        optimal_font_size = base_font_size
        
        temp_img = Image.new('RGB', (100, 100))
        temp_draw = ImageDraw.Draw(temp_img)
        
        for test_size in range(base_font_size, max_font_size + 10, 10):
            test_font = None
            for font_file in ['arial.ttf', 'comic.ttf', 'times.ttf']:
                font_path = f"C:/Windows/Fonts/{font_file}"
                try:
                    if os.path.exists(font_path):
                        test_font = ImageFont.truetype(font_path, test_size)
                        break
                except:
                    continue
            
            if test_font is None:
                test_font = ImageFont.load_default()
            
            max_line_width = width - 40
            # For square format, ignore line breaks and treat text as one continuous stream
            continuous_text = text.replace('\n', ' ')
            lines = [continuous_text]
            total_height = 0
            
            for line in lines:
                if line.strip():
                    # For square format, don't wrap text - use single line height
                    total_height += int(test_size * line_spacing)
                else:
                    total_height += int(test_size * line_spacing)
            
            # For square format, text area is only 10% of height, so adjust available height accordingly
            text_area_height = int(height * 0.10)
            available_height = text_area_height - 20  # Leave some padding
            if total_height <= available_height:
                optimal_font_size = test_size
            else:
                break
        
        scaled_font_size = optimal_font_size
        
        # For square format, cap the font size to prevent it from being too large
        # Since text area is only 10% of height, limit font size accordingly
        max_font_size_for_square = int(height * 0.08)  # 8% of height as max font size
        scaled_font_size = min(scaled_font_size, max_font_size_for_square)
        
        print(f"DEBUG: Square - Optimal font size: {scaled_font_size} (from preview size: {font_size}, max: {max_font_size_for_square})")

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
            'Segoe UI': ['segoeui.ttf', 'segoeuib.ttf', 'segoeuii.ttf', 'segoeuiz.ttf']
        }

        font_files = font_mapping.get(font_name, [])
        font_files.extend([
            f"{font_name}.ttf", f"{font_name}.TTF", f"{font_name.lower()}.ttf",
            f"{font_name.lower()}.TTF", f"{font_name.replace(' ', '')}.ttf",
            f"{font_name.replace(' ', '').lower()}.ttf"
        ])

        for font_file in font_files:
            font_path = f"C:/Windows/Fonts/{font_file}"
            try:
                if os.path.exists(font_path):
                    font = ImageFont.truetype(font_path, scaled_font_size)
                    print(f"DEBUG: Successfully loaded font '{font_name}' from {font_path}")
                    break
            except Exception as e:
                continue

        if font is None:
            print(f"DEBUG: Could not load font '{font_name}', using default font")
            font = ImageFont.load_default()
            
        return font

    def _add_scrolling_text_overlay(self, frame, text, font, line_spacing, width, height, current_time, total_duration):
        """Add scrolling text overlay at the bottom of the frame"""
        # Convert to PIL for text overlay
        frame_pil = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
        draw = ImageDraw.Draw(frame_pil)
        
        # Calculate text area (bottom of video)
        # For square format, text area is 10% of height (image takes 90%)
        text_area_height = int(height * 0.10)  # 10% of height for text area
        text_area_y = height - text_area_height
        
        # Create black background for text area
        black_bg = Image.new('RGB', (width, text_area_height), (0, 0, 0))
        frame_pil.paste(black_bg, (0, text_area_y))
        
        # For square format, ignore line breaks and treat text as one continuous stream
        # Replace line breaks with spaces to create one continuous line
        continuous_text = text.replace('\n', ' ')
        lines = [continuous_text]
        
        # Calculate line height
        font_size = font.size if hasattr(font, 'size') else 40
        line_height = int(font_size * line_spacing)
        
        # Calculate total text width for scrolling (no wrapping for square format)
        max_line_width = 0
        for line in lines:
            if line.strip():
                # For square format, don't wrap text - use the full line
                bbox = draw.textbbox((0, 0), line, font=font)
                line_width = bbox[2] - bbox[0]
                max_line_width = max(max_line_width, line_width)
        
        # Calculate scroll animation
        if total_duration > 0:
            # Start text off-screen to the right
            scroll_start = width
            # End with text fully visible (last words visible)
            scroll_end = -(max_line_width + 50)  # Extra padding to ensure last words are visible
            
            # Calculate current scroll position
            progress = current_time / total_duration
            progress = min(1.0, max(0.0, progress))
            
            # Use ease-in-out curve for smooth scrolling
            if progress < 0.1:
                # Start slow
                ease_progress = progress / 0.1 * 0.3
            elif progress > 0.9:
                # End slow
                ease_progress = 0.7 + (progress - 0.9) / 0.1 * 0.3
            else:
                # Linear in middle
                ease_progress = 0.3 + (progress - 0.1) / 0.8 * 0.4
            
            current_x = scroll_start + (scroll_end - scroll_start) * ease_progress
        else:
            current_x = 0
        
        # Draw each line of text (no wrapping for square format)
        current_y = text_area_y + 10  # 10px margin from top of text area
        
        for line_idx, line in enumerate(lines):
            if line.strip():
                # For square format, don't wrap text - draw the full line
                # Get text bounding box
                bbox = draw.textbbox((0, 0), line, font=font)
                text_width = bbox[2] - bbox[0]
                text_height = bbox[3] - bbox[1]
                
                # Calculate text position
                text_x = current_x
                text_y = current_y
                
                # Draw text with white color and black outline for better visibility
                outline_color = (0, 0, 0)  # Black outline
                text_color = (255, 255, 255)  # White text
                
                # Draw outline
                for dx in [-2, -1, 0, 1, 2]:
                    for dy in [-2, -1, 0, 1, 2]:
                        if dx != 0 or dy != 0:
                            draw.text((text_x + dx, text_y + dy), line, fill=outline_color, font=font)
                
                # Draw main text
                draw.text((text_x, text_y), line, fill=text_color, font=font)
                
                # Move to next line (though there should only be one line for square format)
                current_y += line_height
            else:
                # Empty line - just add spacing
                current_y += line_height
        
        # Convert back to OpenCV format
        return cv2.cvtColor(np.array(frame_pil), cv2.COLOR_RGB2BGR)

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

    def _add_audio_to_video(self, video_path):
        """Add audio to the video using moviepy"""
        try:
            if not MOVIEPY_AVAILABLE:
                print("DEBUG: moviepy not available, skipping audio addition")
                return
            
            # Load the video
            video = VideoFileClip(video_path)
            
            from audio_enhance import prepare_audio_clip_for_video_export

            voice_settings = getattr(self, "_voice_enhancement", None)
            audio_clips = []
            for audio_file, duration in self.audio_files:
                if os.path.exists(audio_file):
                    clip = AudioFileClip(audio_file)
                    audio_clips.append(
                        prepare_audio_clip_for_video_export(clip, audio_file, voice_settings)
                    )
            
            if audio_clips:
                # Concatenate all audio clips
                final_audio = concatenate_audioclips(audio_clips)
                
                # Set the audio to the video
                video_with_audio = video
                video_with_audio.audio = final_audio
                
                # Create temporary output path
                temp_output = video_path.replace('.mp4', '_with_audio.mp4')
                
                # Write the video with audio
                from video_formats import get_encoding_crf, get_encoding_preset
                quality = getattr(self, '_output_quality', 'medium')
                video_with_audio.write_videofile(
                    temp_output, codec='libx264', audio_codec='aac',
                    ffmpeg_params=['-crf', str(get_encoding_crf(quality)), '-preset', get_encoding_preset(quality)],
                    threads=4,
                    logger=None,
                )
                
                # Replace the original file
                import shutil
                shutil.move(temp_output, video_path)
                
                # Clean up
                video.close()
                final_audio.close()
                for clip in audio_clips:
                    clip.close()
                    
                print(f"DEBUG: Audio successfully added to square video: {video_path}")
            else:
                print("DEBUG: No audio clips to add to square video")
                video.close()
                
        except Exception as e:
            print(f"DEBUG: Error adding audio to square video: {e}")
            # If audio addition fails, the video will still be created without audio
