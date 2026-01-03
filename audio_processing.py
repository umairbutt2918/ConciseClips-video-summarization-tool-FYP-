import os
import logging
import re
import subprocess
from pathlib import Path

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

class AudioProcessor:
    """
    A class to extract audio from video files using ffmpeg
    """
    
    def __init__(self, output_dir=None):
        """
        Initialize the AudioProcessor
        
        Args:
            output_dir (str): Directory to save extracted audio files (optional)
        """
        # Get the directory of this script (same as video_download.py)
        self.base_dir = os.path.dirname(os.path.abspath(__file__))
        
        # Set default output directory relative to script location
        if output_dir is None:
            self.output_dir = os.path.join(self.base_dir, "output_files", "audio")
        else:
            self.output_dir = output_dir
            
        self.supported_formats = ['.mp4', '.mov', '.avi', '.mkv']
        
        # Create output directory if it doesn't exist
        self._create_output_directory()
    
    def _create_output_directory(self):
        """Create output directory if it doesn't exist"""
        try:
            if not os.path.exists(self.output_dir):
                os.makedirs(self.output_dir)
                logger.info(f"Created audio output directory: {self.output_dir}")
            else:
                logger.info(f"Audio output directory exists: {self.output_dir}")
        except Exception as e:
            logger.error(f"Error creating output directory: {str(e)}")
            raise
    
    def is_supported_format(self, file_path):
        """
        Check if the file format is supported
        
        Args:
            file_path (str): Path to the video file
            
        Returns:
            bool: True if supported, False otherwise
        """
        file_extension = Path(file_path).suffix.lower()
        return file_extension in self.supported_formats
    
    def extract_audio(self, video_path, output_filename=None, audio_format='wav'):
        """
        Extract audio from video file and save it
        
        Args:
            video_path (str): Path to the input video file
            output_filename (str): Custom output filename (optional)
            audio_format (str): Audio format for output ('wav', 'mp3', 'aac', etc.)
            
        Returns:
            str: Path to the extracted audio file
        """
        try:
            # Validate input file
            if not os.path.exists(video_path):
                raise FileNotFoundError(f"Video file not found: {video_path}")
            
            if not self.is_supported_format(video_path):
                raise ValueError(f"Unsupported file format. Supported formats: {self.supported_formats}")
            
            logger.info(f"Processing video file (ffmpeg): {video_path}")
            print(f"DEBUG: AudioProcessor - Processing video file (ffmpeg): {video_path}")
            print(f"DEBUG: AudioProcessor - Output directory: {self.output_dir}")
            
            # Generate output filename if not provided
            if output_filename is None:
                video_name = Path(video_path).stem
                # Sanitize the filename to remove special characters
                sanitized_name = sanitize_filename(video_name)
                output_filename = f"{sanitized_name}_audio.{audio_format}"
            
            # Create full output path
            output_path = os.path.join(self.output_dir, output_filename)

            # Use ffmpeg to extract audio directly in Whisper‑ready format
            logger.info("Extracting audio with ffmpeg (16kHz mono PCM)...")
            print(f"DEBUG: AudioProcessor - Running ffmpeg to extract audio to: {output_path}")

            Path(self.output_dir).mkdir(parents=True, exist_ok=True)

            # Always produce 16kHz mono WAV for Whisper, regardless of requested extension
            # (we still honor the extension name for compatibility with rest of pipeline)
            cmd = [
                "ffmpeg",
                "-y",
                "-i", video_path,
                "-vn",                  # no video
                "-acodec", "pcm_s16le", # 16‑bit PCM
                "-ar", "16000",         # 16kHz
                "-ac", "1",             # mono
                output_path,
            ]

            logger.info(f"ffmpeg command: {' '.join(cmd)}")
            result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)

            if result.returncode != 0:
                logger.error(f"ffmpeg audio extraction failed: {result.stderr}")
                raise RuntimeError(f"ffmpeg audio extraction failed with code {result.returncode}")

            logger.info("Audio extraction completed successfully!")
            logger.info(f"Audio file size: {os.path.getsize(output_path) / (1024*1024):.2f} MB")
            return output_path
            
        except Exception as e:
            logger.error(f"Error extracting audio: {str(e)}")
            raise
    
    def get_video_info(self, video_path):
        """
        Get information about the video file
        
        Args:
            video_path (str): Path to the video file
            
        Returns:
            dict: Video information
        """
        try:
            if not os.path.exists(video_path):
                raise FileNotFoundError(f"Video file not found: {video_path}")

            # Use ffprobe (part of ffmpeg) to get basic metadata without MoviePy
            cmd = [
                "ffprobe",
                "-v", "error",
                "-select_streams", "v:0",
                "-show_entries", "stream=width,height,r_frame_rate,duration",
                "-of", "default=noprint_wrappers=1:nokey=1",
                video_path,
            ]
            result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            if result.returncode != 0:
                logger.error(f"ffprobe failed: {result.stderr}")
                raise RuntimeError("ffprobe failed while getting video info")

            lines = result.stdout.strip().splitlines()
            # Expected order: width, height, r_frame_rate, duration
            width = int(lines[0]) if len(lines) > 0 else None
            height = int(lines[1]) if len(lines) > 1 else None
            fps_str = lines[2] if len(lines) > 2 else "0/1"
            duration = float(lines[3]) if len(lines) > 3 else 0.0

            # r_frame_rate comes like '30000/1001'
            try:
                num, den = fps_str.split("/")
                fps = float(num) / float(den) if float(den) != 0 else 0.0
            except Exception:
                fps = 0.0

            info = {
                'duration': duration,
                'fps': fps,
                'size': (width, height),
                'has_audio': True,  # assume video has audio; refined checks can be added if needed
                'filename': os.path.basename(video_path),
                'file_size_mb': os.path.getsize(video_path) / (1024 * 1024),
            }

            return info

        except Exception as e:
            logger.error(f"Error getting video info: {str(e)}")
            raise

def process_video_file(video_path, output_dir=None, audio_format='wav'):
    """
    Convenience function to process a single video file
    
    Args:
        video_path (str): Path to the video file
        output_dir (str): Output directory for audio files (optional)
        audio_format (str): Audio format for output
        
    Returns:
        str: Path to the extracted audio file
    """
    processor = AudioProcessor(output_dir)
    return processor.extract_audio(video_path, audio_format=audio_format)

# Example usage and testing
def test_audio_processing():
    """Test function to demonstrate audio processing"""
    try:
        # Initialize processor
        processor = AudioProcessor()
        
        # Example video file (replace with actual path)
        video_path = "sample_video.mp4"  # Replace with your video file
        
        if os.path.exists(video_path):
            # Get video info
            info = processor.get_video_info(video_path)
            logger.info("Video Information:")
            for key, value in info.items():
                logger.info(f"  {key}: {value}")
            
            # Extract audio
            audio_path = processor.extract_audio(video_path)
            logger.info(f"Audio extracted to: {audio_path}")
        else:
            logger.warning(f"Test video file not found: {video_path}")
            logger.info("Please provide a valid video file path to test")
    
    except Exception as e:
        logger.error(f"Error in test: {str(e)}")

if __name__ == "__main__":
    # Run test when script is executed directly
    test_audio_processing()
