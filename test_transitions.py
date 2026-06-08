import cv2
import numpy as np
import os
import json
from PIL import Image, ImageDraw, ImageFont

def apply_transition_effect(frame, old_image, new_image, transition_type, progress, y, height, width):
    """Apply transition effect between images"""
    # Create a copy of the frame
    result_frame = frame.copy()
    
    if transition_type == 'Crossfade':
        # Crossfade: blend between old and new image
        alpha = progress
        result_frame[y:y+height, 0:width] = cv2.addWeighted(
            old_image, 1 - alpha, new_image, alpha, 0
        )
    
    elif transition_type == 'Fade In/Out':
        # Fade in the new image over the old image
        alpha = progress
        result_frame[y:y+height, 0:width] = cv2.addWeighted(
            old_image, 1 - alpha, new_image, alpha, 0
        )
    
    elif transition_type == 'Zoom In':
        # Zoom in effect
        scale = 1.0 + (progress * 0.5)  # Scale from 1.0 to 1.5
        scaled_width = int(width * scale)
        scaled_height = int(height * scale)
        scaled_img = cv2.resize(new_image, (scaled_width, scaled_height))
        
        # Center the scaled image
        start_x = max(0, (scaled_width - width) // 2)
        start_y = max(0, (scaled_height - height) // 2)
        end_x = min(scaled_width, start_x + width)
        end_y = min(scaled_height, start_y + height)
        
        result_frame[y:y+height, 0:width] = scaled_img[start_y:end_y, start_x:end_x]
    
    elif transition_type == 'Zoom Out':
        # Zoom out effect
        scale = 1.5 - (progress * 0.5)  # Scale from 1.5 to 1.0
        scaled_width = int(width * scale)
        scaled_height = int(height * scale)
        scaled_img = cv2.resize(new_image, (scaled_width, scaled_height))
        
        # Center the scaled image
        start_x = max(0, (scaled_width - width) // 2)
        start_y = max(0, (scaled_height - height) // 2)
        end_x = min(scaled_width, start_x + width)
        end_y = min(scaled_height, start_y + height)
        
        result_frame[y:y+height, 0:width] = scaled_img[start_y:end_y, start_x:end_x]
    
    elif transition_type == 'Slide Left':
        # Slide from right to left
        offset = int(width * (1 - progress))
        # Ensure valid indices
        if offset >= 0 and offset + width <= new_image.shape[1]:
            result_frame[y:y+height, 0:width] = new_image[:, offset:offset+width]
        else:
            # Fallback to crossfade if indices are invalid
            alpha = progress
            result_frame[y:y+height, 0:width] = cv2.addWeighted(
                old_image, 1 - alpha, new_image, alpha, 0
            )
    
    elif transition_type == 'Slide Right':
        # Slide from left to right
        offset = int(width * progress)
        # Ensure valid indices
        if offset >= 0 and offset + width <= new_image.shape[1]:
            result_frame[y:y+height, 0:width] = new_image[:, offset:offset+width]
        else:
            # Fallback to crossfade if indices are invalid
            alpha = progress
            result_frame[y:y+height, 0:width] = cv2.addWeighted(
                old_image, 1 - alpha, new_image, alpha, 0
            )
    
    elif transition_type == 'Slide Up':
        # Slide from bottom to top
        offset = int(height * (1 - progress))
        # Ensure valid indices
        if offset >= 0 and offset + height <= new_image.shape[0]:
            result_frame[y:y+height, 0:width] = new_image[offset:offset+height, :]
        else:
            # Fallback to crossfade if indices are invalid
            alpha = progress
            result_frame[y:y+height, 0:width] = cv2.addWeighted(
                old_image, 1 - alpha, new_image, alpha, 0
            )
    
    elif transition_type == 'Slide Down':
        # Slide from top to bottom
        offset = int(height * progress)
        # Ensure valid indices
        if offset >= 0 and offset + height <= new_image.shape[0]:
            result_frame[y:y+height, 0:width] = new_image[offset:offset+height, :]
        else:
            # Fallback to crossfade if indices are invalid
            alpha = progress
            result_frame[y:y+height, 0:width] = cv2.addWeighted(
                old_image, 1 - alpha, new_image, alpha, 0
            )
    
    elif transition_type == 'Wipe Left':
        # Wipe from right to left
        wipe_width = int(width * progress)
        if wipe_width > 0:
            result_frame[y:y+height, 0:wipe_width] = new_image[:, width-wipe_width:width]
    
    elif transition_type == 'Wipe Right':
        # Wipe from left to right
        wipe_width = int(width * progress)
        if wipe_width > 0:
            result_frame[y:y+height, width-wipe_width:width] = new_image[:, 0:wipe_width]
    
    elif transition_type == 'Dissolve':
        # Dissolve effect using random noise
        mask = np.random.random((height, width)) < progress
        mask = mask.astype(np.uint8) * 255
        mask = cv2.cvtColor(mask, cv2.COLOR_GRAY2BGR)
        result_frame[y:y+height, 0:width] = cv2.addWeighted(
            old_image, 1 - progress, new_image, progress, 0
        )
    
    elif transition_type == 'Blur Transition':
        # Blur transition
        if progress < 0.5:
            # Blur out old image
            blur_amount = int(20 * (progress * 2))
            blurred_old = cv2.GaussianBlur(old_image, (blur_amount, blur_amount), 0)
            result_frame[y:y+height, 0:width] = blurred_old
        else:
            # Blur in new image
            blur_amount = int(20 * ((1 - progress) * 2))
            blurred_new = cv2.GaussianBlur(new_image, (blur_amount, blur_amount), 0)
            result_frame[y:y+height, 0:width] = blurred_new
    
    return result_frame

def test_transitions():
    """Test transition effects with images from a draft"""
    
    # Load a draft to get images
    draft_path = "drafts/Woman_In_RedDress3Groups.json"
    
    if not os.path.exists(draft_path):
        print(f"ERROR: Draft file not found: {draft_path}")
        return
    
    # Load draft data
    with open(draft_path, 'r') as f:
        draft_data = json.load(f)
    
    # Get images from the first group
    if isinstance(draft_data, list) and len(draft_data) > 0:
        group_data = draft_data[0]
        images = group_data.get('images', [])
    else:
        print("ERROR: Invalid draft format")
        return
    
    if len(images) < 2:
        print("ERROR: Need at least 2 images for transition test")
        return
    
    print(f"Found {len(images)} images in draft")
    
    # Test parameters
    width, height = 800, 600
    fps = 30
    transition_duration = 30  # 1 second at 30fps
    
    # Create output directory
    output_dir = "test_output"
    os.makedirs(output_dir, exist_ok=True)
    
    # Test different transition types
    transition_types = ['Crossfade', 'Zoom In', 'Slide Left', 'Slide Right', 'Wipe Left', 'Wipe Right']
    
    for transition_type in transition_types:
        print(f"\nTesting transition: {transition_type}")
        
        # Create video writer
        output_path = os.path.join(output_dir, f"test_{transition_type.lower().replace(' ', '_')}.mp4")
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        out = cv2.VideoWriter(output_path, fourcc, fps, (width, height))
        
        if not out.isOpened():
            print(f"ERROR: Could not open video writer for {transition_type}")
            continue
        
        # Load first image
        img1_path = images[0]
        img1 = cv2.imread(img1_path)
        if img1 is None:
            print(f"ERROR: Could not load image: {img1_path}")
            continue
        
        # Resize first image
        img1_resized = cv2.resize(img1, (width, height))
        
        # Load second image
        img2_path = images[1] if len(images) > 1 else images[0]
        img2 = cv2.imread(img2_path)
        if img2 is None:
            print(f"ERROR: Could not load image: {img2_path}")
            continue
        
        # Resize second image
        img2_resized = cv2.resize(img2, (width, height))
        
        # Write first image for 1 second (30 frames)
        for _ in range(30):
            out.write(img1_resized)
        
        # Apply transition
        print(f"Applying {transition_type} transition...")
        for frame_num in range(transition_duration):
            progress = frame_num / transition_duration
            
            # Create frame with transition
            frame = img1_resized.copy()
            frame = apply_transition_effect(
                frame, img1_resized, img2_resized, transition_type, progress,
                0, height, width
            )
            
            out.write(frame)
            print(f"  Frame {frame_num + 1}/{transition_duration}, progress: {progress:.2f}")
        
        # Write second image for 1 second (30 frames)
        for _ in range(30):
            out.write(img2_resized)
        
        # Release video writer
        out.release()
        print(f"Created test video: {output_path}")
    
    print(f"\nTest completed! Check the '{output_dir}' folder for test videos.")

if __name__ == "__main__":
    test_transitions()
