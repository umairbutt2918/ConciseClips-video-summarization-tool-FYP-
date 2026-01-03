import os
import logging
import re
from pathlib import Path
import librosa
import soundfile as sf
from pydub import AudioSegment
from pydub.utils import make_chunks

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

class AudioSummarizer:
    """
    A class to create audio summaries by cutting relevant segments from original audio
    """
    
    def __init__(self, text_dir="output_files/text", audio_dir="output_files/audio", summary_text_dir="output_files/text_summary", output_dir="output_files/audio_summary"):
        """
        Initialize the AudioSummarizer
        
        Args:
            text_dir (str): Directory containing text files
            audio_dir (str): Directory containing audio files
            summary_text_dir (str): Directory containing summary files
            output_dir (str): Directory to save audio summary files
        """
        # Get the directory of this script
        self.base_dir = os.path.dirname(os.path.abspath(__file__))
        
        # Set directories relative to script location
        self.text_dir = os.path.join(self.base_dir, text_dir) if not os.path.isabs(text_dir) else text_dir
        self.audio_dir = os.path.join(self.base_dir, audio_dir) if not os.path.isabs(audio_dir) else audio_dir
        self.summary_text_dir = os.path.join(self.base_dir, summary_text_dir) if not os.path.isabs(summary_text_dir) else summary_text_dir
        self.output_dir = os.path.join(self.base_dir, output_dir) if not os.path.isabs(output_dir) else output_dir
        
        # Create output directory if it doesn't exist
        self._create_output_directory()
    
    def _create_output_directory(self):
        """Create output directory if it doesn't exist"""
        try:
            if not os.path.exists(self.output_dir):
                os.makedirs(self.output_dir)
                logger.info(f"Created audio summary output directory: {self.output_dir}")
            else:
                logger.info(f"Audio summary output directory exists: {self.output_dir}")
                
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
            
            logger.info(f"Parsed {len(segments)} audio segments from summary (sorted chronologically)")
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
            segments (list): List of audio segments
            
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
    
    def _create_timeline_report(self, segments, audio_summary_path):
        """
        Create a detailed timeline report for the audio summary
        
        Args:
            segments (list): List of audio segments
            audio_summary_path (str): Path to the audio summary file
        """
        try:
            # Create timeline report filename
            base_name = Path(audio_summary_path).stem
            timeline_path = os.path.join(self.output_dir, f"{base_name}_timeline.txt")
            
            with open(timeline_path, 'w', encoding='utf-8') as f:
                f.write("Audio Summary Timeline Report\n")
                f.write("=" * 50 + "\n\n")
                f.write(f"Audio Summary: {os.path.basename(audio_summary_path)}\n")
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
    
    def cut_audio_segments(self, audio_path, segments, output_filename=None):
        """
        Cut audio segments from the original audio file
        
        Args:
            audio_path (str): Path to the original audio file
            segments (list): List of segments to cut
            output_filename (str): Custom output filename (optional)
            
        Returns:
            str: Path to the created audio summary file
        """
        try:
            logger.info(f"Loading audio file: {os.path.basename(audio_path)}")
            
            # Load audio file using pydub
            audio = AudioSegment.from_wav(audio_path)
            logger.info(f"Audio loaded: {len(audio)/1000:.2f} seconds")
            
            # Create audio summary by concatenating segments
            audio_summary = AudioSegment.empty()
            total_duration = 0
            
            logger.info(f"Cutting {len(segments)} audio segments...")
            
            for i, segment in enumerate(segments, 1):
                start_ms = segment['start_seconds'] * 1000  # Convert to milliseconds
                end_ms = segment['end_seconds'] * 1000
                
                # Extract segment
                segment_audio = audio[start_ms:end_ms]
                
                # Add to summary
                audio_summary += segment_audio
                total_duration += segment['duration']
                
                logger.info(f"  Segment {i}: [{segment['start_time']} - {segment['end_time']}] "
                          f"({segment['duration']:.1f}s) - {segment['text'][:50]}...")
            
            # Generate output filename
            if output_filename is None:
                base_name = Path(audio_path).stem.replace('_audio', '')
                output_filename = f"{base_name}_audio_summary.wav"
            
            output_path = os.path.join(self.output_dir, output_filename)
            
            # Save audio summary
            audio_summary.export(output_path, format="wav")
            
            logger.info(f"Audio summary created: {os.path.basename(output_path)}")
            logger.info(f"Total duration: {total_duration:.1f} seconds")
            logger.info(f"Original duration: {len(audio)/1000:.1f} seconds")
            logger.info(f"Compression ratio: {(total_duration / (len(audio)/1000)) * 100:.1f}%")
            
            # Create timeline report
            self._create_timeline_report(segments, output_path)
            
            return output_path
            
        except Exception as e:
            logger.error(f"Error cutting audio segments: {str(e)}")
            raise
    
    def create_audio_summary(self, audio_timestamp_summary_path, audio_path, output_filename=None):
        """
        Create audio summary from timestamp summary and original audio
        
        Args:
            audio_timestamp_summary_path (str): Path to the audio timestamp summary file
            audio_path (str): Path to the original audio file
            output_filename (str): Custom output filename (optional)
            
        Returns:
            str: Path to the created audio summary file
        """
        try:
            # Parse timestamp summary
            segments = self.parse_audio_timestamp_summary(audio_timestamp_summary_path)
            
            if not segments:
                logger.warning("No segments found in timestamp summary")
                return None
            
            # Cut audio segments
            audio_summary_path = self.cut_audio_segments(audio_path, segments, output_filename)
            
            return audio_summary_path
            
        except Exception as e:
            logger.error(f"Error creating audio summary: {str(e)}")
            raise
    
    def process_all_files(self):
        """
        Process all audio timestamp summary files to create audio summaries
        
        Returns:
            list: List of paths to created audio summary files
        """
        logger.info("=== Creating Audio Summaries ===")
        
        # Check if directories exist
        if not os.path.exists(self.text_dir):
            logger.warning(f"Text directory not found: {self.text_dir}")
            return []
        
        if not os.path.exists(self.audio_dir):
            logger.warning(f"Audio directory not found: {self.audio_dir}")
            return []
        
        # Find all audio timestamp summary files
        summary_files = []
        # Look in the summary directory for audio timestamp summary files
        if os.path.exists(self.summary_text_dir):
            for file in os.listdir(self.summary_text_dir):
                if file.endswith('_audio_timestamps_summary.txt') or file.endswith('_transcribe_audio_timestamps_summary.txt'):
                    summary_files.append(os.path.join(self.summary_text_dir, file))
        
        # Debug: Show what files were found
        print(f"DEBUG: Audio summarizer - Summary files found: {[os.path.basename(f) for f in summary_files]}")
        if os.path.exists(self.audio_dir):
            audio_files = os.listdir(self.audio_dir)
            print(f"DEBUG: Audio summarizer - Audio files available: {audio_files}")
        else:
            print("DEBUG: Audio summarizer - Audio directory does not exist")
        
        if not summary_files:
            logger.info("No audio timestamp summary files found.")
            return []
        
        logger.info(f"Found {len(summary_files)} audio timestamp summary file(s)")
        
        # Process each summary file
        audio_summaries = []
        
        for summary_file in summary_files:
            try:
                # Find corresponding audio file
                # Handle different summary file naming patterns
                summary_basename = Path(summary_file).stem
                
                # Try different patterns to find the matching audio file
                possible_audio_files = []
                
                # Pattern 1: Remove _audio_timestamps_summary suffix
                if summary_basename.endswith('_audio_timestamps_summary'):
                    base_name = summary_basename.replace('_audio_timestamps_summary', '')
                    possible_audio_files.append(f"{base_name}_audio.wav")
                
                # Pattern 2: Remove _transcribe_audio_timestamps_summary suffix
                if summary_basename.endswith('_transcribe_audio_timestamps_summary'):
                    base_name = summary_basename.replace('_transcribe_audio_timestamps_summary', '')
                    possible_audio_files.append(f"{base_name}_audio.wav")
                
                # Pattern 3: Extract base name and look for _audio.wav
                base_name = summary_basename
                for suffix in ['_transcribe_audio_timestamps_summary', '_audio_timestamps_summary']:
                    if base_name.endswith(suffix):
                        base_name = base_name.replace(suffix, '')
                        break
                
                # Remove any duplicate _audio suffix
                if base_name.endswith('_audio'):
                    base_name = base_name.replace('_audio', '')
                
                possible_audio_files.append(f"{base_name}_audio.wav")
                
                # Find the first existing audio file
                audio_file = None
                for possible_file in possible_audio_files:
                    possible_path = os.path.join(self.audio_dir, possible_file)
                    if os.path.exists(possible_path):
                        audio_file = possible_path
                        break
                
                if audio_file is None:
                    logger.warning(f"No audio file found for {os.path.basename(summary_file)}")
                    logger.warning(f"Looked for: {[os.path.basename(f) for f in possible_audio_files]}")
                    continue
                
                logger.info(f"\nProcessing: {os.path.basename(summary_file)}")
                
                # Create audio summary
                audio_summary_path = self.create_audio_summary(summary_file, audio_file)
                
                if audio_summary_path:
                    audio_summaries.append(audio_summary_path)
                    logger.info(f"  ✓ Created audio summary")
                    
            except Exception as e:
                logger.error(f"  ✗ Error processing {os.path.basename(summary_file)}: {str(e)}")
                continue
        
        logger.info(f"\n=== Audio Summary Complete ===")
        logger.info(f"Successfully created {len(audio_summaries)} audio summary file(s)")
        
        return audio_summaries

def create_audio_summaries(text_dir="output_files/text", audio_dir="output_files/audio", summary_text_dir="output_files/text_summary", output_dir="output_files/audio_summary"):
    """
    Convenience function to create audio summaries for all files
    
    Args:
        text_dir (str): Directory containing text files
        audio_dir (str): Directory containing audio files
        summary_text_dir (str): Directory containing summary files
        output_dir (str): Directory to save audio summary files
        
    Returns:
        list: List of paths to created audio summary files
    """
    summarizer = AudioSummarizer(text_dir, audio_dir, summary_text_dir, output_dir)
    return summarizer.process_all_files()

# Example usage and testing
def test_audio_summarizer():
    """Test function to demonstrate audio summary creation"""
    try:
        # Initialize summarizer
        summarizer = AudioSummarizer()
        
        # Process all files
        audio_summaries = summarizer.process_all_files()
        
        if audio_summaries:
            logger.info("Audio summaries created:")
            for file_path in audio_summaries:
                logger.info(f"  - {os.path.basename(file_path)}")
        else:
            logger.info("No files found to process")
    
    except Exception as e:
        logger.error(f"Error in test: {str(e)}")

if __name__ == "__main__":
    # Run test when script is executed directly
    test_audio_summarizer()
