"""
Main Video Processor - Routes to format-specific processors
"""

from video_processor_portrait import PortraitVideoProcessor
from video_processor_landscape import LandscapeVideoProcessor
from video_processor_square import SquareVideoProcessor

class VideoProcessor:
    """Main video processor that routes to format-specific processors"""
    
    def __init__(self):
        self.portrait_processor = PortraitVideoProcessor()
        self.landscape_processor = LandscapeVideoProcessor()
        self.square_processor = SquareVideoProcessor()
    
    def create_video(self, groups_data, settings, output_path=None, frame_progress_callback=None):
        """Create video using the appropriate format processor"""
        
        # Get the selected format from settings
        format_name = settings.get('format', settings.get('video_format', 'TikTok Portrait (9:16)'))
        
        print(f"DEBUG: Selected format: {format_name}")
        
        # Route to the appropriate processor based on format
        if 'Portrait' in format_name or '9:16' in format_name:
            print("DEBUG: Using Portrait Video Processor")
            return self.portrait_processor.create_video(groups_data, settings, output_path, frame_progress_callback)
        
        elif 'Landscape' in format_name or '16:9' in format_name:
            print("DEBUG: Using Landscape Video Processor")
            return self.landscape_processor.create_video(groups_data, settings, output_path, frame_progress_callback)
        
        elif 'Square' in format_name or '1:1' in format_name:
            print("DEBUG: Using Square Video Processor")
            return self.square_processor.create_video(groups_data, settings, output_path, frame_progress_callback)
        
        else:
            # Default to portrait format
            print("DEBUG: Unknown format, defaulting to Portrait Video Processor")
            return self.portrait_processor.create_video(groups_data, settings, output_path, frame_progress_callback)
    
    def cleanup(self):
        """Clean up temporary files from all processors"""
        try:
            self.portrait_processor.cleanup()
            self.landscape_processor.cleanup()
            self.square_processor.cleanup()
        except Exception as e:
            print(f"DEBUG: Error during cleanup: {e}")
