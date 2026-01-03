import os
import logging
import re
from pathlib import Path
import cv2
import tempfile
import subprocess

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

class VideoSummarizer:
    """
    A class to create video summaries by cutting relevant segments from original video
    """
    
    def __init__(self, text_dir="output_files/text", video_dir="input_videos", summary_text_dir="output_files/text_summary", output_dir="output_files/video"):
        """
        Initialize the VideoSummarizer
        
        Args:
            text_dir (str): Directory containing text files
            video_dir (str): Directory containing original video files
            summary_text_dir (str): Directory containing summary files
            output_dir (str): Directory to save video summary files
        """
        # Get the directory of this script
        self.base_dir = os.path.dirname(os.path.abspath(__file__))
        
        # Set directories relative to script location
        self.text_dir = os.path.join(self.base_dir, text_dir) if not os.path.isabs(text_dir) else text_dir
        self.video_dir = os.path.join(self.base_dir, video_dir) if not os.path.isabs(video_dir) else video_dir
        self.summary_text_dir = os.path.join(self.base_dir, summary_text_dir) if not os.path.isabs(summary_text_dir) else summary_text_dir
        self.output_dir = os.path.join(self.base_dir, output_dir) if not os.path.isabs(output_dir) else output_dir
        
        # Create output directory if it doesn't exist
        self._create_output_directory()
    
    def _create_output_directory(self):
        """Create output directory if it doesn't exist"""
        try:
            if not os.path.exists(self.output_dir):
                os.makedirs(self.output_dir)
                logger.info(f"Created video summary output directory: {self.output_dir}")
            else:
                logger.info(f"Video summary output directory exists: {self.output_dir}")
                
        except Exception as e:
            logger.error(f"Error creating output directory: {str(e)}")
            raise
    
    def parse_audio_timestamp_summary(self, summary_path):
        """
        Parse audio timestamp summary file and extract segments with timestamps
        
        Args:
            summary_path (str): Path to the audio timestamp summary file
            
        Returns:
            list: List of dictionaries with timestamp and text information
        """
        try:
            segments = []
            
            with open(summary_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Find the "Matching Audio Segments:" section
            if "Matching Audio Segments:" not in content:
                logger.warning("No matching audio segments found in summary file")
                logger.warning(f"Content preview: {content[:200]}...")
                return segments
            
            # Split content to get only the segments part
            segments_section = content.split("Matching Audio Segments:")[1]
            logger.info(f"Segments section length: {len(segments_section)}")
            
            # Parse each segment
            segment_blocks = segments_section.split("Segment ")
            logger.info(f"Found {len(segment_blocks)} segment blocks")
            
            for i, block in enumerate(segment_blocks[1:], 1):  # Skip the first empty element
                lines = block.strip().split('\n')
                logger.info(f"Processing segment {i}: {len(lines)} lines")
                if len(lines) < 3:
                    logger.info(f"  Skipping segment {i}: too few lines")
                    continue
                
                # Find the timestamp line (skip the first line which is "1:", "2:", etc.)
                timestamp_line = None
                for line in lines:
                    if line.startswith("Timestamp:"):
                        timestamp_line = line
                        break
                
                if not timestamp_line:
                    logger.info(f"  No timestamp line found in segment {i}")
                    continue
                
                logger.info(f"  Timestamp line: {timestamp_line}")
                timestamp_match = re.search(r'Timestamp: \[(\d{2}:\d{2}) - (\d{2}:\d{2})\]', timestamp_line)
                
                if timestamp_match:
                    start_time = timestamp_match.group(1)
                    end_time = timestamp_match.group(2)
                    
                    # Convert to seconds
                    start_seconds = self._time_to_seconds(start_time)
                    end_seconds = self._time_to_seconds(end_time)
                    
                    # Extract original text
                    original_text = ""
                    for line in lines[1:]:
                        if line.startswith("Original Text:"):
                            original_text = line.replace("Original Text:", "").strip()
                            break
                    
                    segments.append({
                        'start_time': start_time,
                        'end_time': end_time,
                        'start_seconds': start_seconds,
                        'end_seconds': end_seconds,
                        'text': original_text,
                        'duration': end_seconds - start_seconds
                    })
                    logger.info(f"  ✓ Added segment: [{start_time} - {end_time}] {original_text[:30]}...")
                else:
                    logger.info(f"  ✗ No timestamp match for: {timestamp_line}")
            
            # Sort segments by start time to maintain chronological order
            segments.sort(key=lambda x: x['start_seconds'])
            
            # Validate chronological order and remove overlapping segments
            segments = self._validate_and_clean_segments(segments)
            
            logger.info(f"Parsed {len(segments)} video segments from summary (sorted chronologically)")
            return segments
            
        except Exception as e:
            logger.error(f"Error parsing audio timestamp summary: {str(e)}")
            raise
    
    def _time_to_seconds(self, time_str):
        """Convert MM:SS format to seconds"""
        try:
            minutes, seconds = map(int, time_str.split(':'))
            return minutes * 60 + seconds
        except:
            return 0
    
    def _seconds_to_time(self, seconds):
        """Convert seconds to MM:SS format"""
        minutes = int(seconds // 60)
        seconds = int(seconds % 60)
        return f"{minutes:02d}:{seconds:02d}"
    
    def _validate_and_clean_segments(self, segments):
        """
        Validate and clean segments to ensure proper chronological order
        
        Args:
            segments (list): List of video segments
            
        Returns:
            list: Cleaned and validated segments in chronological order
        """
        if not segments:
            return segments
        
        # Sort by start time to ensure chronological order
        segments.sort(key=lambda x: x['start_seconds'])
        
        # Remove overlapping segments and merge close ones
        cleaned_segments = []
        current_segment = None
        
        for segment in segments:
            if current_segment is None:
                current_segment = segment
                continue
            
            # Check for overlap or very close segments (within 2 seconds)
            time_gap = segment['start_seconds'] - current_segment['end_seconds']
            
            if time_gap <= 2.0:  # Merge close segments
                # Extend current segment to include the new one
                current_segment['end_seconds'] = max(current_segment['end_seconds'], segment['end_seconds'])
                current_segment['end_time'] = self._seconds_to_time(current_segment['end_seconds'])
                current_segment['duration'] = current_segment['end_seconds'] - current_segment['start_seconds']
                current_segment['text'] += f" {segment['text']}"  # Combine text
                logger.info(f"  Merged segments: [{current_segment['start_time']} - {current_segment['end_time']}]")
            else:
                # Add current segment and start new one
                cleaned_segments.append(current_segment)
                current_segment = segment
        
        # Add the last segment
        if current_segment is not None:
            cleaned_segments.append(current_segment)
        
        # Final validation: ensure no negative durations
        final_segments = []
        for segment in cleaned_segments:
            if segment['duration'] > 0:
                final_segments.append(segment)
            else:
                logger.warning(f"  Skipped invalid segment: {segment['start_time']} - {segment['end_time']}")
        
        logger.info(f"  Cleaned segments: {len(segments)} -> {len(final_segments)}")
        return final_segments
    
    def cut_video_segments(self, video_path, segments, output_filename=None):
        """
        Cut video segments from the original video file
        
        Args:
            video_path (str): Path to the original video file
            segments (list): List of segments to cut
            output_filename (str): Custom output filename (optional)
            
        Returns:
            str: Path to the created video summary file
        """
        try:
            # Generate output filename
            if output_filename is None:
                base_name = Path(video_path).stem
                # Sanitize the filename to remove special characters
                sanitized_name = sanitize_filename(base_name)
                output_filename = f"{sanitized_name}_video_summary.mp4"
            
            output_path = os.path.join(self.output_dir, output_filename)

            logger.info(f"Cutting {len(segments)} video segments with ffmpeg (stream copy)...")
            print(f"DEBUG: Video summarizer - Using ffmpeg stream‑copy for {len(segments)} segments")

            # Use a temp directory for intermediate segment files and concat list
            temp_dir = Path(tempfile.mkdtemp(prefix="summary_segments_"))
            segment_files = []
            total_duration = 0.0

            # Create individual segment files using -ss/-t and -c copy
            for i, segment in enumerate(segments, 1):
                start_time = segment['start_seconds']
                end_time = segment['end_seconds']
                duration = max(0.0, end_time - start_time)
                total_duration += duration

                seg_path = temp_dir / f"seg_{i:03d}.mp4"
                cmd = [
                    "ffmpeg",
                    "-y",
                    "-ss", str(start_time),
                    "-i", video_path,
                    "-t", str(duration),
                    "-c", "copy",
                    str(seg_path),
                ]

                logger.info(
                    f"  Segment {i}: [{segment['start_time']} - {segment['end_time']}] "
                    f"({segment['duration']:.1f}s) - {segment['text'][:50]}..."
                )
                logger.info(f"  ffmpeg cmd: {' '.join(cmd)}")
                result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
                if result.returncode != 0:
                    logger.error(f"ffmpeg segment creation failed for segment {i}: {result.stderr}")
                    raise RuntimeError(f"ffmpeg segment creation failed for segment {i}")

                segment_files.append(seg_path)

            # Create concat file
            concat_file = temp_dir / "segments.txt"
            with concat_file.open("w", encoding="utf-8") as f:
                for seg in segment_files:
                    f.write(f"file '{seg.as_posix()}'\n")

            # Concatenate with stream copy
            cmd_concat = [
                "ffmpeg",
                "-y",
                "-f", "concat",
                "-safe", "0",
                "-i", str(concat_file),
                "-c", "copy",
                output_path,
            ]

            logger.info(f"Concatenating segments with ffmpeg (stream copy)...")
            logger.info(f"ffmpeg concat cmd: {' '.join(cmd_concat)}")
            result = subprocess.run(cmd_concat, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            if result.returncode != 0:
                logger.error(f"ffmpeg concat failed: {result.stderr}")
                raise RuntimeError("ffmpeg concat failed for video summary")

            if not os.path.exists(output_path) or os.path.getsize(output_path) == 0:
                raise RuntimeError("Video summary file was not created or is empty")

            logger.info(f"Video summary created: {os.path.basename(output_path)}")
            logger.info(f"Total duration: {total_duration:.1f} seconds")

            # We no longer have direct access to original duration without opening the file;
            # keep previous behavior by computing from segments if needed.
            original_total = segments[-1]['end_seconds'] - segments[0]['start_seconds']
            if original_total > 0:
                logger.info(f"Compression ratio (approx): {(total_duration / original_total) * 100:.1f}%")

            # Create timeline report
            self._create_timeline_report(segments, output_path)

            return output_path
            
        except Exception as e:
            logger.error(f"Error cutting video segments: {str(e)}")
            raise
    
    def _create_timeline_report(self, segments, video_summary_path):
        """
        Create a detailed timeline report for the video summary
        
        Args:
            segments (list): List of video segments
            video_summary_path (str): Path to the video summary file
        """
        try:
            # Create timeline report filename
            base_name = Path(video_summary_path).stem
            timeline_path = os.path.join(self.output_dir, f"{base_name}_timeline.txt")
            
            with open(timeline_path, 'w', encoding='utf-8') as f:
                f.write("Video Summary Timeline Report\n")
                f.write("=" * 50 + "\n\n")
                f.write(f"Video Summary: {os.path.basename(video_summary_path)}\n")
                f.write(f"Total Segments: {len(segments)}\n")
                
                total_duration = sum(segment['duration'] for segment in segments)
                f.write(f"Total Duration: {total_duration:.1f} seconds\n\n")
                
                f.write("Chronological Timeline:\n")
                f.write("-" * 50 + "\n\n")
                
                for i, segment in enumerate(segments, 1):
                    f.write(f"Segment {i}:\n")
                    f.write(f"  Time: [{segment['start_time']} - {segment['end_time']}]\n")
                    f.write(f"  Duration: {segment['duration']:.1f}s\n")
                    f.write(f"  Text: {segment['text']}\n")
                    f.write("-" * 30 + "\n\n")
            
            logger.info(f"Timeline report created: {os.path.basename(timeline_path)}")
            
        except Exception as e:
            logger.error(f"Error creating timeline report: {str(e)}")
    
    def create_video_summary(self, audio_timestamp_summary_path, video_path, output_filename=None):
        """
        Create video summary from timestamp summary and original video
        
        Args:
            audio_timestamp_summary_path (str): Path to the audio timestamp summary file
            video_path (str): Path to the original video file
            output_filename (str): Custom output filename (optional)
            
        Returns:
            str: Path to the created video summary file
        """
        try:
            print(f"DEBUG: Video summarizer - Parsing audio timestamp summary: {os.path.basename(audio_timestamp_summary_path)}")
            
            # Parse timestamp summary
            segments = self.parse_audio_timestamp_summary(audio_timestamp_summary_path)
            
            print(f"DEBUG: Video summarizer - Parsed {len(segments)} segments")
            
            if not segments:
                logger.warning("No segments found in timestamp summary")
                print("DEBUG: Video summarizer - No segments found, returning None")
                return None
            
            print(f"DEBUG: Video summarizer - Cutting video segments from: {os.path.basename(video_path)}")
            
            # Cut video segments
            video_summary_path = self.cut_video_segments(video_path, segments, output_filename)
            
            print(f"DEBUG: Video summarizer - Video summary created: {video_summary_path}")
            return video_summary_path
            
        except Exception as e:
            logger.error(f"Error creating video summary: {str(e)}")
            print(f"DEBUG: Video summarizer - Error in create_video_summary: {str(e)}")
            raise
    
    def process_all_files(self):
        """
        Process all audio timestamp summary files to create video summaries
        
        Returns:
            list: List of paths to created video summary files
        """
        print("DEBUG: Video summarizer - process_all_files() called")
        logger.info("=== Creating Video Summaries ===")
        
        # Check if directories exist
        if not os.path.exists(self.text_dir):
            logger.warning(f"Text directory not found: {self.text_dir}")
            return []
        
        if not os.path.exists(self.video_dir):
            logger.warning(f"Video directory not found: {self.video_dir}")
            return []
        
        # Find all audio timestamp summary files
        summary_files = []
        # Look in the summary directory for audio timestamp summary files
        if os.path.exists(self.summary_text_dir):
            for file in os.listdir(self.summary_text_dir):
                if file.endswith('_audio_timestamps_summary.txt') or file.endswith('_transcribe_audio_timestamps_summary.txt'):
                    summary_files.append(os.path.join(self.summary_text_dir, file))
        
        # Debug: Show what files were found
        print(f"DEBUG: Video summarizer - Summary files found: {[os.path.basename(f) for f in summary_files]}")
        print(f"DEBUG: Video summarizer - Looking in directory: {self.summary_text_dir}")
        print(f"DEBUG: Video summarizer - Video directory: {self.video_dir}")
        print(f"DEBUG: Video summarizer - Output directory: {self.output_dir}")
        
        if os.path.exists(self.summary_text_dir):
            all_files = os.listdir(self.summary_text_dir)
            print(f"DEBUG: Video summarizer - All files in summary directory: {all_files}")
        else:
            print("DEBUG: Video summarizer - Summary text directory does not exist")
            
        if os.path.exists(self.video_dir):
            video_files = os.listdir(self.video_dir)
            print(f"DEBUG: Video summarizer - Video files available: {video_files}")
        else:
            print("DEBUG: Video summarizer - Video directory does not exist")
        
        if not summary_files:
            logger.info("No audio timestamp summary files found.")
            print("DEBUG: Video summarizer - No audio timestamp summary files found!")
            print("DEBUG: Video summarizer - This means audio timestamp summaries were not created")
            return []
        
        logger.info(f"Found {len(summary_files)} audio timestamp summary file(s)")
        
        # Process each summary file
        video_summaries = []
        
        for summary_file in summary_files:
            try:
                print(f"DEBUG: Video summarizer - Processing summary file: {os.path.basename(summary_file)}")
                
                # Find corresponding video file
                # Handle different summary file naming patterns
                summary_basename = Path(summary_file).stem
                print(f"DEBUG: Video summarizer - Summary basename: {summary_basename}")
                
                # Try different patterns to find the matching video file
                possible_video_files = []
                
                # Pattern 1: Remove _audio_timestamps_summary suffix
                if summary_basename.endswith('_audio_timestamps_summary'):
                    base_name = summary_basename.replace('_audio_timestamps_summary', '')
                    possible_video_files.append(f"{base_name}.mp4")
                    possible_video_files.append(f"{base_name}.mov")
                    possible_video_files.append(f"{base_name}.avi")
                
                # Pattern 2: Remove _transcribe_audio_timestamps_summary suffix
                if summary_basename.endswith('_transcribe_audio_timestamps_summary'):
                    base_name = summary_basename.replace('_transcribe_audio_timestamps_summary', '')
                    possible_video_files.append(f"{base_name}.mp4")
                    possible_video_files.append(f"{base_name}.mov")
                    possible_video_files.append(f"{base_name}.avi")
                
                # Pattern 3: Extract base name and look for video files
                base_name = summary_basename
                for suffix in ['_transcribe_audio_timestamps_summary', '_audio_timestamps_summary']:
                    if base_name.endswith(suffix):
                        base_name = base_name.replace(suffix, '')
                        break
                
                # Remove any duplicate suffixes
                if base_name.endswith('_audio'):
                    base_name = base_name.replace('_audio', '')
                
                possible_video_files.append(f"{base_name}.mp4")
                possible_video_files.append(f"{base_name}.mov")
                possible_video_files.append(f"{base_name}.avi")
                
                # Find the first existing video file
                video_file = None
                print(f"DEBUG: Video summarizer - Looking for video files: {possible_video_files}")
                for possible_file in possible_video_files:
                    possible_path = os.path.join(self.video_dir, possible_file)
                    print(f"DEBUG: Video summarizer - Checking: {possible_path} (exists: {os.path.exists(possible_path)})")
                    if os.path.exists(possible_path):
                        video_file = possible_path
                        print(f"DEBUG: Video summarizer - Found video file: {video_file}")
                        break
                
                # If no sanitized filename found, try to find the original video file
                if video_file is None:
                    print("DEBUG: Video summarizer - No matching video file found, looking for any video file")
                    # Look for any video file in the input_videos directory
                    video_extensions = ['.mp4', '.mov', '.avi', '.mkv', '.wmv', '.flv', '.webm']
                    for file in os.listdir(self.video_dir):
                        if any(file.lower().endswith(ext) for ext in video_extensions):
                            video_file = os.path.join(self.video_dir, file)
                            logger.info(f"Found original video file: {os.path.basename(video_file)}")
                            print(f"DEBUG: Video summarizer - Found original video file: {video_file}")
                            break
                
                if video_file is None:
                    logger.warning(f"No video file found for {os.path.basename(summary_file)}")
                    logger.warning(f"Looked for: {[os.path.basename(f) for f in possible_video_files]}")
                    print(f"DEBUG: Video summarizer - No video file found, skipping")
                    continue
                
                logger.info(f"\nProcessing: {os.path.basename(summary_file)}")
                print(f"DEBUG: Video summarizer - Creating video summary from: {os.path.basename(summary_file)} and {os.path.basename(video_file)}")
                
                # Create video summary
                video_summary_path = self.create_video_summary(summary_file, video_file)
                
                if video_summary_path:
                    video_summaries.append(video_summary_path)
                    logger.info(f"  ✓ Created video summary")
                    print(f"DEBUG: Video summarizer - Video summary created: {video_summary_path}")
                else:
                    print(f"DEBUG: Video summarizer - Video summary creation returned None")
                    
            except Exception as e:
                logger.error(f"  ✗ Error processing {os.path.basename(summary_file)}: {str(e)}")
                print(f"DEBUG: Video summarizer - Error: {str(e)}")
                continue
        
        logger.info(f"\n=== Video Summary Complete ===")
        logger.info(f"Successfully created {len(video_summaries)} video summary file(s)")
        
        return video_summaries

def create_video_summaries(text_dir="output_files/text", video_dir="input_videos", summary_text_dir="output_files/text_summary", output_dir="output_files/video"):
    """
    Convenience function to create video summaries for all files
    
    Args:
        text_dir (str): Directory containing text files
        video_dir (str): Directory containing original video files
        summary_text_dir (str): Directory containing summary files
        output_dir (str): Directory to save video summary files
        
    Returns:
        list: List of paths to created video summary files
    """
    summarizer = VideoSummarizer(text_dir, video_dir, summary_text_dir, output_dir)
    return summarizer.process_all_files()

# Example usage and testing
def test_video_summarizer():
    """Test function to demonstrate video summary creation"""
    try:
        # Initialize summarizer
        summarizer = VideoSummarizer()
        
        # Process all files
        video_summaries = summarizer.process_all_files()
        
        if video_summaries:
            logger.info("Video summaries created:")
            for file_path in video_summaries:
                logger.info(f"  - {os.path.basename(file_path)}")
        else:
            logger.info("No files found to process")
    
    except Exception as e:
        logger.error(f"Error in test: {str(e)}")

if __name__ == "__main__":
    # Run test when script is executed directly
    test_video_summarizer()
