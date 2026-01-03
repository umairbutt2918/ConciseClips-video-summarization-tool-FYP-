import torch
import os
import sys
import re
import argparse
import shutil
from pathlib import Path
from model import VideoSummarizationModels
from audio_processing import AudioProcessor
from text_extractor import TextExtractor
from text_summarizer import TextSummarizer
# from frames import FrameExtractor  # Disabled while output work is paused
from audio_timestamp_summary import create_audio_timestamp_summaries
from audio_summarizer import create_audio_summaries
from video_summarizer import create_video_summaries
import logging

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(message)s')
logger = logging.getLogger(__name__)

def sanitize_filename(filename):
    """
    Sanitize filename by removing special characters and replacing with safe alternatives
    
    Args:
        filename (str): Original filename
        
    Returns:
        str: Sanitized filename safe for file operations
    """
    # Remove or replace problematic characters
    # Replace common problematic characters with safe alternatives
    replacements = {
        '？': '?',
        '｜': '|',
        '：': ':',
        '，': ',',
        '。': '.',
        '！': '!',
        '？': '?',
        '；': ';',
        '（': '(',
        '）': ')',
        '【': '[',
        '】': ']',
        '《': '<',
        '》': '>',
        '、': ',',
        '·': '.',
        '…': '...',
        '—': '-',
        '–': '-',
        '"': '"',
        '"': '"',
        ''': "'",
        ''': "'",
        '&': 'and',
        '/': '_',
        '\\': '_',
        ':': '_',
        '*': '_',
        '?': '_',
        '<': '_',
        '>': '_',
        '|': '_'
    }
    
    # Apply replacements
    sanitized = filename
    for old_char, new_char in replacements.items():
        sanitized = sanitized.replace(old_char, new_char)
    
    # Remove any remaining non-ASCII characters and problematic characters
    sanitized = re.sub(r'[^\w\s\-_\.]', '_', sanitized)
    
    # Replace multiple underscores/spaces with single underscore
    sanitized = re.sub(r'[_\s]+', '_', sanitized)
    
    # Remove leading/trailing underscores and dots
    sanitized = sanitized.strip('_.')
    
    # Ensure filename is not empty
    if not sanitized:
        sanitized = 'sanitized_file'
    
    return sanitized

def check_cuda_availability():
    """
    Check CUDA availability and provide detailed information
    """
    logger.info("=== CUDA Device Check ===")
    
    # Check if CUDA is available
    cuda_available = torch.cuda.is_available()
    logger.info(f"CUDA Available: {cuda_available}")
    
    if cuda_available:
        # Get CUDA device count
        device_count = torch.cuda.device_count()
        logger.info(f"Number of CUDA devices: {device_count}")
        
        # Get current device
        current_device = torch.cuda.current_device()
        logger.info(f"Current CUDA device: {current_device}")
        
        # Get device properties
        for i in range(device_count):
            device_props = torch.cuda.get_device_properties(i)
            logger.info(f"Device {i}: {device_props.name}")
            logger.info(f"  - Memory: {device_props.total_memory / 1024**3:.2f} GB")
            logger.info(f"  - Compute Capability: {device_props.major}.{device_props.minor}")
    else:
        logger.warning("CUDA is not available. Models will run on CPU.")
        logger.info("For better performance, consider installing CUDA-compatible PyTorch")
    
    return cuda_available

def create_output_directory():
    """
    Create output_files directory if it doesn't exist
    """
    output_dir = "output_files"
    
    try:
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)
            logger.info(f"Created directory: {output_dir}")
        else:
            logger.info(f"Directory already exists: {output_dir}")
        
        # Create subdirectories for different outputs
        subdirs = ["audio", "video", "text", "text_summary", "image"]
        for subdir in subdirs:
            subdir_path = os.path.join(output_dir, subdir)
            if not os.path.exists(subdir_path):
                os.makedirs(subdir_path)
                logger.info(f"Created subdirectory: {subdir_path}")
        
        return output_dir
        
    except Exception as e:
        logger.error(f"Error creating output directory: {str(e)}")
        raise

def extract_video_name_from_files():
    """
    Extract video name from processed files in output_files directory
    Returns the base video name (e.g., 'What_is_a_Lightning_Network_Cryptocurrency_Basics')
    """
    try:
        # Check text_summary directory for summary files
        text_summary_dir = "output_files/text_summary"
        if os.path.exists(text_summary_dir):
            for file in os.listdir(text_summary_dir):
                if file.endswith('_summary.txt') and not file.endswith('_audio_timestamps_summary.txt'):
                    # Extract base name (remove _summary.txt suffix)
                    base_name = file.replace('_summary.txt', '')
                    # Remove _audio_transcribe if present
                    if base_name.endswith('_audio_transcribe'):
                        base_name = base_name.replace('_audio_transcribe', '')
                    # Remove _audio if present
                    if base_name.endswith('_audio'):
                        base_name = base_name.replace('_audio', '')
                    if base_name:
                        logger.info(f"Extracted video name: {base_name}")
                        return base_name
        
        # Fallback: check audio files
        audio_dir = "output_files/audio"
        if os.path.exists(audio_dir):
            for file in os.listdir(audio_dir):
                if file.endswith('_audio.wav') or file.endswith('_audio_fixed.wav'):
                    base_name = file.replace('_audio.wav', '').replace('_audio_fixed.wav', '')
                    if base_name:
                        logger.info(f"Extracted video name from audio: {base_name}")
                        return base_name
        
        # Fallback: check video files
        video_dir = "output_files/video"
        if os.path.exists(video_dir):
            for file in os.listdir(video_dir):
                if file.endswith('_video_summary.mp4'):
                    base_name = file.replace('_video_summary.mp4', '')
                    if base_name:
                        logger.info(f"Extracted video name from video: {base_name}")
                        return base_name
        
        logger.warning("Could not extract video name from files")
        return None
        
    except Exception as e:
        logger.error(f"Error extracting video name: {str(e)}")
        return None

def move_output_to_database(video_name, user_id=None):
    """
    Move output_files directory to output_files_db/{user_id}/{video_name}/ (user scoped)
    
    Args:
        video_name (str): Name of the video to use as folder name
        user_id (str|int): Optional user identifier for scoping outputs
    """
    try:
        if not video_name:
            logger.warning("No video name provided, skipping database move")
            return False
        
        output_dir = "output_files"
        db_dir = "output_files_db"
        user_dir = os.path.join(db_dir, str(user_id)) if user_id is not None else db_dir
        target_dir = os.path.join(user_dir, video_name)
        
        if not os.path.exists(output_dir):
            logger.warning(f"Output directory {output_dir} does not exist, skipping move")
            return False
        
        # Create output_files_db directory if it doesn't exist
        if not os.path.exists(user_dir):
            os.makedirs(user_dir)
            logger.info(f"Created database directory: {user_dir}")
        
        # Remove target directory if it already exists (shouldn't happen, but just in case)
        if os.path.exists(target_dir):
            logger.warning(f"Target directory {target_dir} already exists, removing it")
            shutil.rmtree(target_dir)
        
        # Move entire output_files directory to target
        shutil.move(output_dir, target_dir)
        logger.info(f"Moved output_files to {target_dir}")
        
        return True
        
    except Exception as e:
        logger.error(f"Error moving output to database: {str(e)}")
        return False

def clear_input_videos():
    """
    Delete all files from input_videos directory after processing is complete
    """
    try:
        input_videos_dir = "input_videos"
        
        if not os.path.exists(input_videos_dir):
            logger.info(f"Input videos directory {input_videos_dir} does not exist, skipping cleanup")
            return True
        
        # Get all files in the directory
        files = [f for f in os.listdir(input_videos_dir) if os.path.isfile(os.path.join(input_videos_dir, f))]
        
        if not files:
            logger.info(f"No files found in {input_videos_dir}, skipping cleanup")
            return True
        
        # Delete all files
        deleted_count = 0
        for file in files:
            try:
                file_path = os.path.join(input_videos_dir, file)
                os.remove(file_path)
                deleted_count += 1
                logger.info(f"Deleted input video: {file}")
            except Exception as e:
                logger.error(f"Error deleting {file}: {str(e)}")
        
        logger.info(f"Cleared {deleted_count} file(s) from {input_videos_dir}")
        return True
        
    except Exception as e:
        logger.error(f"Error clearing input videos directory: {str(e)}")
        return False

def process_video_files():
    """
    Process all video files in input_videos directory and extract audio
    """
    logger.info("=== Processing Video Files ===")
    
    # Get the directory of this script
    base_dir = os.path.dirname(os.path.abspath(__file__))
    input_videos_dir = os.path.join(base_dir, "input_videos")
    
    # Check if input_videos directory exists
    if not os.path.exists(input_videos_dir):
        logger.info("No input_videos directory found. Creating it...")
        os.makedirs(input_videos_dir)
        logger.info("input_videos directory created. Please add video files to process.")
        return []
    
    # Initialize audio processor
    audio_processor = AudioProcessor()
    
    # Get all video files in input_videos directory
    video_extensions = ['.mp4', '.mov', '.avi', '.mkv', '.wmv', '.flv', '.webm']
    video_files = []
    
    for file in os.listdir(input_videos_dir):
        if any(file.lower().endswith(ext) for ext in video_extensions):
            video_files.append(os.path.join(input_videos_dir, file))
    
    if not video_files:
        logger.info("No video files found in input_videos directory.")
        logger.info("Supported formats: MP4, MOV, AVI, MKV, WMV, FLV, WebM")
        return []
    
    logger.info(f"Found {len(video_files)} video file(s) to process:")
    for video_file in video_files:
        logger.info(f"  - {os.path.basename(video_file)}")
    
    # Process each video file
    processed_audio_files = []
    
    for video_file in video_files:
        try:
            logger.info(f"\nProcessing: {os.path.basename(video_file)}")
            print(f"DEBUG: Processing video file: {video_file}")
            
            # Get video info
            video_info = audio_processor.get_video_info(video_file)
            logger.info(f"  Duration: {video_info['duration']:.2f} seconds")
            logger.info(f"  Size: {video_info['file_size_mb']:.2f} MB")
            logger.info(f"  Has Audio: {video_info['has_audio']}")
            print(f"DEBUG: Video info - Duration: {video_info['duration']:.2f}s, Has Audio: {video_info['has_audio']}")
            
            if not video_info['has_audio']:
                logger.warning(f"  No audio track found in {os.path.basename(video_file)}")
                print(f"DEBUG: Skipping {os.path.basename(video_file)} - no audio track")
                continue
            
            # Extract audio
            print(f"DEBUG: Extracting audio from {os.path.basename(video_file)}")
            audio_path = audio_processor.extract_audio(video_file)
            processed_audio_files.append(audio_path)
            logger.info(f"  ✓ Audio extracted to: {os.path.basename(audio_path)}")
            print(f"DEBUG: Audio extracted to: {audio_path}")
            
        except Exception as e:
            logger.error(f"  ✗ Error processing {os.path.basename(video_file)}: {str(e)}")
            print(f"DEBUG: Error processing {os.path.basename(video_file)}: {str(e)}")
            continue
    
    logger.info(f"\n=== Audio Processing Complete ===")
    logger.info(f"Successfully processed {len(processed_audio_files)} audio file(s)")
    
    return processed_audio_files

def transcribe_audio_files(models):
    """
    Transcribe all audio files using the existing Whisper model
    
    Args:
        models: VideoSummarizationModels instance with loaded Whisper model
        
    Returns:
        list: List of paths to saved transcription files
    """
    logger.info("=== Transcribing Audio Files ===")
    
    try:
        # Initialize text extractor with existing Whisper model
        text_extractor = TextExtractor(whisper_model=models.whisper_model)
        
        # Process all audio files
        transcription_files = text_extractor.process_all_audio_files()
        
        return transcription_files
        
    except Exception as e:
        logger.error(f"Error in audio transcription: {str(e)}")
        raise

def summarize_text_files(models, summary_length=0.5):
    """
    Summarize all transcription files using the existing BART model
    
    Args:
        models: VideoSummarizationModels instance with loaded BART model
        summary_length (float): Summary length as percentage (0.1 = 10%, 0.5 = 50%, etc.)
        
    Returns:
        list: List of paths to saved summary files
    """
    logger.info("=== Summarizing Text Files ===")
    
    try:
        # Initialize text summarizer with existing BART model
        text_summarizer = TextSummarizer(bart_model=models.summarizer, summary_length=summary_length)
        
        # Process all transcription files
        summary_files = text_summarizer.process_all_transcriptions()
        
        return summary_files
        
    except Exception as e:
        logger.error(f"Error in text summarization: {str(e)}")
        raise

def extract_frames_from_videos(models):
    """
    Frame extraction and captioning have been disabled temporarily.
    
    Args:
        models: Unused; kept for interface compatibility.
        
    Returns:
        tuple: Empty dictionaries for frames and captions.
    """
    logger.info("Frame extraction is currently disabled; skipping this step.")
    return {}, {}

def load_models():
    """
    Load all AI models using the VideoSummarizationModels class
    """
    logger.info("=== Loading AI Models ===")
    
    try:
        # Determine device
        device = "cuda" if torch.cuda.is_available() else "cpu"
        logger.info(f"Using device: {device}")
        
        # Initialize and load models
        models = VideoSummarizationModels(device=device)
        
        # Get model information
        model_info = models.get_model_info()
        logger.info("Model loading status:")
        for model_name, is_loaded in model_info["models_loaded"].items():
            status = "✓ Loaded" if is_loaded else "✗ Failed"
            logger.info(f"  {model_name}: {status}")
        
        return models
        
    except Exception as e:
        logger.error(f"Error loading models: {str(e)}")
        raise

def update_progress(stage, stage_name, message, progress_callback=None):
    """Update progress using callback function or JSON file"""
    try:
        progress_data = {
            'stage': stage,
            'total_stages': 8,
            'current_stage': stage_name,
            'message': message,
            'completed': stage == 8,
            'error': None
        }
        
        # Use callback if provided (for Flask app), otherwise write to JSON file
        if progress_callback:
            progress_callback(stage, stage_name, message)
        else:
            # Write progress to a file that Flask can read
            import json
            with open('processing_progress.json', 'w') as f:
                json.dump(progress_data, f)
            
        print(f"Progress: {stage}/8 - {stage_name}: {message}")
        
    except Exception as e:
        print(f"Error updating progress: {e}")

def main(summary_length=0.5, include_timestamps=True, use_cnn_keyframes=False, progress_callback=None, user_id=None):
    """
    Main function to run the application
    
    Args:
        summary_length (float): Summary length as percentage (0.1 = 10%, 0.5 = 50%, etc.)
        include_timestamps (bool): Whether to include timestamps in summaries
        progress_callback (function): Optional callback function for progress updates
    """
    logger.info("=== ConciseClips AI Video Summarizer ===")
    logger.info("Starting application initialization...")
    logger.info(f"Summary length: {summary_length} ({summary_length*100:.1f}%)")
    logger.info(f"Include timestamps: {include_timestamps}")
    
    # Initial progress update
    update_progress(0, "Initializing", "Starting video processing...", progress_callback)
    
    try:
        # Step 1: Check CUDA availability
        update_progress(1, "Loading AI Models", "Loading Whisper, BART, and ViT-GPT2 models...", progress_callback)
        cuda_available = check_cuda_availability()
        
        # Step 2: Create output directory
        update_progress(2, "Audio Processing", "Extracting audio from video files...", progress_callback)
        output_dir = create_output_directory()
        logger.info(f"Output directory ready: {output_dir}")
        
        # Check if there are video files to process
        input_videos_dir = "input_videos"
        if os.path.exists(input_videos_dir):
            video_files = [f for f in os.listdir(input_videos_dir) if f.lower().endswith(('.mp4', '.mov', '.avi', '.mkv', '.wmv', '.flv', '.webm'))]
            logger.info(f"Found {len(video_files)} video file(s) in input_videos directory")
            for video_file in video_files:
                logger.info(f"  - {video_file}")
        else:
            logger.warning("input_videos directory not found")
        
        # Step 3: Load models
        models = load_models()
        
        # Step 4: Process video files and extract audio
        processed_audio_files = process_video_files()
        
        # Debug: Check what audio files were created
        print(f"DEBUG: Audio processing results - {len(processed_audio_files)} audio files created")
        for audio_file in processed_audio_files:
            print(f"  Audio file: {os.path.basename(audio_file)}")
        
        # Step 5: Transcribe audio files to text
        update_progress(3, "Text Extraction", "Transcribing audio to text using Whisper...", progress_callback)
        transcription_files = transcribe_audio_files(models)
        
        # Step 6: Summarize transcription files with custom summary length
        update_progress(4, "Text Summarization", "Generating summaries using BART model...", progress_callback)
        summary_files = summarize_text_files(models, summary_length=summary_length)
        
        # Step 7: Extract frames from videos and generate captions (disabled)
        update_progress(5, "Frame Extraction", "Skipping frame extraction (disabled)...", progress_callback)
        logger.info("Frame extraction and captioning are disabled; skipping this stage.")
        extracted_frames, caption_files = {}, {}
        
        # Step 8: Create audio timestamp summaries
        # Note: These are always created because audio/video summaries need them,
        # but they will be deleted later if include_timestamps is False
        update_progress(6, "Audio Timestamp Summary", "Creating audio timestamp summaries...", progress_callback)
        
        # Debug: Check what files exist before audio timestamp summary
        print("DEBUG: Checking files before audio timestamp summary:")
        text_dir = "output_files/text"
        summary_dir = "output_files/text_summary"
        
        if os.path.exists(text_dir):
            text_files = os.listdir(text_dir)
            print(f"  Text directory files: {text_files}")
        else:
            print("  Text directory does not exist")
            
        if os.path.exists(summary_dir):
            summary_files = os.listdir(summary_dir)
            print(f"  Summary directory files: {summary_files}")
        else:
            print("  Summary directory does not exist")
        
        audio_timestamp_summaries = create_audio_timestamp_summaries()
        
        # Debug: Check what was created
        print(f"DEBUG: Audio timestamp summaries created: {len(audio_timestamp_summaries)}")
        for summary in audio_timestamp_summaries:
            print(f"  Audio timestamp summary: {os.path.basename(summary)}")
        
        # Step 9: Create audio summaries with chronological ordering
        update_progress(7, "Audio Summary", "Creating audio summaries...", progress_callback)
        
        # Debug: Check what files exist before audio summary
        print("DEBUG: Checking files before audio summary:")
        if os.path.exists("output_files/text_summary"):
            summary_files = os.listdir("output_files/text_summary")
            print(f"  Summary files available: {summary_files}")
        
        audio_summaries = create_audio_summaries()
        
        # Debug: Check what was created
        print(f"DEBUG: Audio summaries created: {len(audio_summaries)}")
        for summary in audio_summaries:
            print(f"  Audio summary: {os.path.basename(summary)}")
        
        # Step 10: Create video summaries with chronological ordering
        update_progress(8, "Video Summary", "Creating final video summaries...", progress_callback)
        
        # Debug: Check what files exist before video summary
        print("DEBUG: Checking files before video summary:")
        if os.path.exists("output_files/text_summary"):
            summary_files = os.listdir("output_files/text_summary")
            print(f"  Summary files available: {summary_files}")
            
            # Check specifically for audio timestamp summary files
            audio_timestamp_files = [f for f in summary_files if f.endswith('_audio_timestamps_summary.txt')]
            print(f"  Audio timestamp summary files: {audio_timestamp_files}")
        
        if os.path.exists("input_videos"):
            video_files = os.listdir("input_videos")
            print(f"  Video files available: {video_files}")
        
        print("DEBUG: About to call create_video_summaries()")
        video_summaries = create_video_summaries()
        print("DEBUG: create_video_summaries() completed")
        
        # Wait and verify all video files are fully written to disk
        # MoviePy's write_videofile might return before the file is completely flushed
        import time
        if video_summaries:
            logger.info("Verifying video files are fully written to disk...")
            
            # Verify all video files exist, are not empty, and have stable file sizes
            for video_summary in video_summaries:
                if os.path.exists(video_summary):
                    # Check file size stability to ensure write is complete
                    previous_size = 0
                    stable_count = 0
                    max_checks = 20  # Check up to 20 times (10 seconds max)
                    
                    for i in range(max_checks):
                        current_size = os.path.getsize(video_summary)
                        if current_size == previous_size and current_size > 0:
                            stable_count += 1
                            if stable_count >= 3:  # File size stable for 3 checks (1.5 seconds)
                                logger.info(f"Video file verified: {os.path.basename(video_summary)} ({current_size} bytes)")
                                break
                        else:
                            stable_count = 0
                        previous_size = current_size
                        time.sleep(0.5)  # Wait 0.5 seconds between checks
                    
                    if not os.path.exists(video_summary) or os.path.getsize(video_summary) == 0:
                        logger.warning(f"Video summary file is empty or not found: {video_summary}")
                else:
                    logger.warning(f"Video summary file not found: {video_summary}")
            
            logger.info("All video files verified and ready")
        
        # Step 11: Delete timestamp files if include_timestamps was False
        # (They were needed for audio/video summaries, but we don't want to show them)
        if not include_timestamps:
            logger.info("Deleting timestamp summary files (timestamps were disabled)...")
            text_summary_dir = "output_files/text_summary"
            if os.path.exists(text_summary_dir):
                deleted_count = 0
                for file in os.listdir(text_summary_dir):
                    if file.endswith('_audio_timestamps_summary.txt'):
                        file_path = os.path.join(text_summary_dir, file)
                        try:
                            os.remove(file_path)
                            deleted_count += 1
                            logger.info(f"  Deleted timestamp file: {file}")
                        except Exception as e:
                            logger.error(f"  Error deleting {file}: {str(e)}")
                if deleted_count > 0:
                    logger.info(f"Deleted {deleted_count} timestamp summary file(s)")
        
        # Debug: Check what was created
        print(f"DEBUG: Video summaries created: {len(video_summaries)}")
        for summary in video_summaries:
            print(f"  Video summary: {os.path.basename(summary)}")
            
        # Debug: Check if video output directory exists and what's in it
        if os.path.exists("output_files/video"):
            video_output_files = os.listdir("output_files/video")
            print(f"DEBUG: Files in video output directory: {video_output_files}")
        else:
            print("DEBUG: Video output directory does not exist")
        
        # Final progress update
        update_progress(8, "Processing Complete", "All processing stages completed successfully", progress_callback)
        
        # Success message
        logger.info("=== Initialization Complete ===")
        logger.info("All systems ready!")
        logger.info(f"CUDA Available: {cuda_available}")
        logger.info(f"Output Directory: {output_dir}")
        logger.info("Models loaded and ready for processing")
        
        if processed_audio_files:
            logger.info(f"Audio files extracted: {len(processed_audio_files)}")
            for audio_file in processed_audio_files:
                logger.info(f"  - {os.path.basename(audio_file)}")
        else:
            logger.info("No audio files were processed")
        
        if transcription_files:
            logger.info(f"Transcription files created: {len(transcription_files)}")
            for transcription_file in transcription_files:
                logger.info(f"  - {os.path.basename(transcription_file)}")
        else:
            logger.info("No transcription files were created")
        
        if summary_files:
            logger.info(f"Summary files created: {len(summary_files)}")
            for summary_file in summary_files:
                logger.info(f"  - {os.path.basename(summary_file)}")
        else:
            logger.info("No summary files were created")
        
        if extracted_frames:
            total_frames = sum(len(frames) for frames in extracted_frames.values())
            logger.info(f"Frames extracted: {total_frames} from {len(extracted_frames)} video(s)")
            for video_file, frames in extracted_frames.items():
                logger.info(f"  - {os.path.basename(video_file)}: {len(frames)} frames")
        else:
            logger.info("No frames were extracted")
        
        if caption_files:
            logger.info(f"Caption files created: {len(caption_files)}")
            for video_file, caption_file in caption_files.items():
                logger.info(f"  - {os.path.basename(caption_file)}")
        else:
            logger.info("No caption files were created")
        
        if audio_timestamp_summaries:
            logger.info(f"Audio timestamp summaries created: {len(audio_timestamp_summaries)}")
            for audio_summary in audio_timestamp_summaries:
                logger.info(f"  - {os.path.basename(audio_summary)}")
        else:
            logger.info("No audio timestamp summaries were created")
        
        if audio_summaries:
            logger.info(f"Audio summaries created: {len(audio_summaries)}")
            for audio_summary in audio_summaries:
                logger.info(f"  - {os.path.basename(audio_summary)}")
        else:
            logger.info("No audio summaries were created")
        
        if video_summaries:
            logger.info(f"Video summaries created: {len(video_summaries)}")
            for video_summary in video_summaries:
                logger.info(f"  - {os.path.basename(video_summary)}")
        else:
            logger.info("No video summaries were created")
        
        # Move output_files to output_files_db after processing completes
        video_name = extract_video_name_from_files()
        if video_name:
            logger.info(f"Moving output to database for video: {video_name}")
            move_output_to_database(video_name, user_id=user_id)
            
            # Delete timestamp files from output_files_db if include_timestamps was False
            if not include_timestamps:
                logger.info("Deleting timestamp summary files from database (timestamps were disabled)...")
                db_dir = "output_files_db"
                video_path = os.path.join(db_dir, video_name)
                text_summary_dir = os.path.join(video_path, "text_summary")
                if os.path.exists(text_summary_dir):
                    deleted_count = 0
                    for file in os.listdir(text_summary_dir):
                        if file.endswith('_audio_timestamps_summary.txt'):
                            file_path = os.path.join(text_summary_dir, file)
                            try:
                                os.remove(file_path)
                                deleted_count += 1
                                logger.info(f"  Deleted timestamp file from database: {file}")
                            except Exception as e:
                                logger.error(f"  Error deleting {file} from database: {str(e)}")
                    if deleted_count > 0:
                        logger.info(f"Deleted {deleted_count} timestamp summary file(s) from database")
        else:
            logger.warning("Could not extract video name, skipping database move")
        
        # Clear input_videos directory after processing is complete
        logger.info("Clearing input_videos directory...")
        clear_input_videos()
        
        return models, processed_audio_files, transcription_files, summary_files, extracted_frames, caption_files, audio_timestamp_summaries, audio_summaries, video_summaries
        
    except Exception as e:
        logger.error(f"Application initialization failed: {str(e)}")
        sys.exit(1)

if __name__ == "__main__":
    # Parse command line arguments
    parser = argparse.ArgumentParser(description='ConciseClips AI Video Summarizer')
    parser.add_argument('--summary_length', type=float, default=0.5, 
                       help='Summary length as decimal (0.1 = 10%, 0.5 = 50%, etc.)')
    parser.add_argument('--include_timestamps', type=str, default='True',
                       help='Whether to include timestamps (True/False)')
    
    args = parser.parse_args()
    
    # Convert string to boolean for include_timestamps
    include_timestamps = args.include_timestamps.lower() in ['true', '1', 'yes', 'on']
    
    # Run the main function with arguments
    models, audio_files, transcription_files, summary_files, extracted_frames, caption_files, audio_timestamp_summaries, audio_summaries, video_summaries = main(
        summary_length=args.summary_length,
        include_timestamps=include_timestamps
    )
    
    # Application completed successfully
    logger.info("Application completed successfully!")
    sys.exit(0)
