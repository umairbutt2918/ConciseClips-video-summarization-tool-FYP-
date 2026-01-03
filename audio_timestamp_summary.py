import os
import logging
import re
from pathlib import Path
from sentence_transformers import SentenceTransformer
import numpy as np
from sklearn.metrics.pairwise import cosine_similarity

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

class AudioTimestampSummarizer:
    """
    A class to create audio timestamp summaries using semantic similarity matching
    """
    
    def __init__(self, text_dir="output_files/text", audio_dir="output_files/audio", summary_dir="output_files/text_summary"):
        """
        Initialize the AudioTimestampSummarizer
        
        Args:
            text_dir (str): Directory containing text files
            audio_dir (str): Directory containing audio files
            summary_dir (str): Directory to save summary files
        """
        # Get the directory of this script
        self.base_dir = os.path.dirname(os.path.abspath(__file__))
        
        # Set directories relative to script location
        self.text_dir = os.path.join(self.base_dir, text_dir) if not os.path.isabs(text_dir) else text_dir
        self.audio_dir = os.path.join(self.base_dir, audio_dir) if not os.path.isabs(audio_dir) else audio_dir
        self.summary_dir = os.path.join(self.base_dir, summary_dir) if not os.path.isabs(summary_dir) else summary_dir
        
        # Initialize sentence transformer for semantic similarity
        self.sentence_model = None
        
        # Create output directory if it doesn't exist
        self._create_output_directory()
    
    def _create_output_directory(self):
        """Create output directory if it doesn't exist"""
        try:
            if not os.path.exists(self.text_dir):
                os.makedirs(self.text_dir)
                logger.info(f"Created text output directory: {self.text_dir}")
            else:
                logger.info(f"Text output directory exists: {self.text_dir}")
                
            if not os.path.exists(self.summary_dir):
                os.makedirs(self.summary_dir)
                logger.info(f"Created summary output directory: {self.summary_dir}")
            else:
                logger.info(f"Summary output directory exists: {self.summary_dir}")
                
        except Exception as e:
            logger.error(f"Error creating output directory: {str(e)}")
            raise
    
    def load_sentence_model(self):
        """Load sentence transformer model for semantic similarity"""
        try:
            logger.info("Loading sentence transformer model...")
            self.sentence_model = SentenceTransformer('all-MiniLM-L6-v2')
            logger.info("Sentence transformer model loaded successfully")
        except Exception as e:
            logger.error(f"Error loading sentence transformer model: {str(e)}")
            raise
    
    def parse_timestamps_file(self, timestamps_path):
        """
        Parse timestamps file and extract segments with timestamps
        
        Args:
            timestamps_path (str): Path to the timestamps file
            
        Returns:
            list: List of dictionaries with timestamp and text information
        """
        try:
            segments = []
            
            with open(timestamps_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Skip the header
            lines = content.split('\n')[2:]  # Skip "=== TIMESTAMPS ===" and empty line
            
            for line in lines:
                line = line.strip()
                if not line:
                    continue
                
                # Parse format: [MM:SS - MM:SS] text
                match = re.match(r'\[(\d{2}:\d{2}) - (\d{2}:\d{2})\] (.+)', line)
                if match:
                    start_time = match.group(1)
                    end_time = match.group(2)
                    text = match.group(3).strip()
                    
                    segments.append({
                        'start_time': start_time,
                        'end_time': end_time,
                        'text': text,
                        'start_seconds': self._time_to_seconds(start_time),
                        'end_seconds': self._time_to_seconds(end_time)
                    })
            
            logger.info(f"Parsed {len(segments)} timestamp segments")
            return segments
            
        except Exception as e:
            logger.error(f"Error parsing timestamps file: {str(e)}")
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
    
    def read_summary_file(self, summary_path):
        """
        Read summary file and extract text content
        
        Args:
            summary_path (str): Path to the summary file
            
        Returns:
            str: Summary text content
        """
        try:
            with open(summary_path, 'r', encoding='utf-8') as f:
                content = f.read().strip()
            
            # Remove word count if present
            if '\n\ntotal_words:' in content:
                content = content.split('\n\ntotal_words:')[0]
            
            return content.strip()
            
        except Exception as e:
            logger.error(f"Error reading summary file: {str(e)}")
            raise
    
    def find_similar_segments(self, summary_text, timestamp_segments, top_k=5):
        """
        Find the most similar timestamp segments to the summary text
        
        Args:
            summary_text (str): Summary text
            timestamp_segments (list): List of timestamp segments
            top_k (int): Number of top similar segments to return
            
        Returns:
            list: List of most similar segments with similarity scores
        """
        try:
            if self.sentence_model is None:
                self.load_sentence_model()
            
            # Split summary into sentences
            summary_sentences = self._split_into_sentences(summary_text)
            
            # Extract text from timestamp segments
            segment_texts = [seg['text'] for seg in timestamp_segments]
            
            # Calculate embeddings
            summary_embeddings = self.sentence_model.encode(summary_sentences)
            segment_embeddings = self.sentence_model.encode(segment_texts)
            
            # Find most similar segments for each summary sentence
            similar_segments = []
            
            for i, summary_sentence in enumerate(summary_sentences):
                # Calculate similarity between this summary sentence and all segments
                similarities = cosine_similarity(
                    summary_embeddings[i].reshape(1, -1),
                    segment_embeddings
                )[0]
                
                # Get top similar segments
                top_indices = np.argsort(similarities)[-top_k:][::-1]
                
                for idx in top_indices:
                    if similarities[idx] > 0.3:  # Minimum similarity threshold
                        similar_segments.append({
                            'summary_sentence': summary_sentence,
                            'segment': timestamp_segments[idx],
                            'similarity': similarities[idx]
                        })
            
            # Remove duplicates and sort by similarity
            unique_segments = {}
            for item in similar_segments:
                key = (item['segment']['start_time'], item['segment']['end_time'])
                if key not in unique_segments or item['similarity'] > unique_segments[key]['similarity']:
                    unique_segments[key] = item
            
            # Sort by timestamp start time (chronological order) instead of similarity
            def get_start_seconds(segment):
                """Convert MM:SS to seconds for sorting"""
                time_str = segment['segment']['start_time']
                parts = time_str.split(':')
                return int(parts[0]) * 60 + int(parts[1])
            
            final_segments = sorted(unique_segments.values(), key=lambda x: get_start_seconds(x))
            
            logger.info(f"Found {len(final_segments)} similar segments")
            return final_segments
            
        except Exception as e:
            logger.error(f"Error finding similar segments: {str(e)}")
            raise
    
    def _split_into_sentences(self, text):
        """Split text into sentences"""
        # Simple sentence splitting (can be improved with nltk)
        sentences = re.split(r'[.!?]+', text)
        return [s.strip() for s in sentences if s.strip()]
    
    def create_audio_timestamp_summary(self, summary_path, timestamps_path, output_filename=None):
        """
        Create audio timestamp summary file
        
        Args:
            summary_path (str): Path to the summary file
            timestamps_path (str): Path to the timestamps file
            output_filename (str): Custom output filename (optional)
            
        Returns:
            str: Path to the created audio timestamp summary file
        """
        try:
            # Read files
            summary_text = self.read_summary_file(summary_path)
            timestamp_segments = self.parse_timestamps_file(timestamps_path)
            
            # Find similar segments
            similar_segments = self.find_similar_segments(summary_text, timestamp_segments)
            
            # Generate output filename
            if output_filename is None:
                base_name = Path(summary_path).stem.replace('_summary', '')
                output_filename = f"{base_name}_audio_timestamps_summary.txt"
            
            output_path = os.path.join(self.summary_dir, output_filename)
            
            # Write audio timestamp summary
            with open(output_path, 'w', encoding='utf-8') as f:
                f.write("Audio Timestamp Summary\n")
                f.write("=" * 50 + "\n\n")
                f.write("Summary Text:\n")
                f.write(summary_text)
                f.write("\n\n" + "=" * 50 + "\n\n")
                f.write("Matching Audio Segments:\n\n")
                
                for i, item in enumerate(similar_segments, 1):
                    segment = item['segment']
                    similarity = item['similarity']
                    summary_sentence = item['summary_sentence']
                    
                    f.write(f"Segment {i}:\n")
                    f.write(f"Timestamp: [{segment['start_time']} - {segment['end_time']}]\n")
                    f.write(f"Original Text: {segment['text']}\n")
                    f.write(f"Summary Sentence: {summary_sentence}\n")
                    f.write(f"Similarity Score: {similarity:.3f}\n")
                    f.write("-" * 40 + "\n\n")
            
            logger.info(f"Audio timestamp summary saved to: {output_filename}")
            return output_path
            
        except Exception as e:
            logger.error(f"Error creating audio timestamp summary: {str(e)}")
            raise
    
    def process_all_files(self):
        """
        Process all summary and timestamp files to create audio timestamp summaries
        
        Returns:
            list: List of paths to created audio timestamp summary files
        """
        logger.info("=== Creating Audio Timestamp Summaries ===")
        
        # Check if text directory exists
        if not os.path.exists(self.text_dir):
            logger.warning(f"Text directory not found: {self.text_dir}")
            return []
        
        # Find all summary and timestamp files
        summary_files = []
        timestamp_files = []
        
        # Look for summary files in the summary directory
        if os.path.exists(self.summary_dir):
            for file in os.listdir(self.summary_dir):
                if file.endswith('_summary.txt'):
                    summary_files.append(os.path.join(self.summary_dir, file))
        
        # Look for timestamp files in the text directory
        for file in os.listdir(self.text_dir):
            if file.endswith('_timestamps.txt'):
                timestamp_files.append(os.path.join(self.text_dir, file))
        
        # Debug: Show what files were found
        print(f"DEBUG: Audio timestamp summary - Summary files found: {[os.path.basename(f) for f in summary_files]}")
        print(f"DEBUG: Audio timestamp summary - Timestamp files found: {[os.path.basename(f) for f in timestamp_files]}")
        
        if not summary_files:
            logger.info("No summary files found.")
            return []
        
        if not timestamp_files:
            logger.info("No timestamp files found.")
            return []
        
        logger.info(f"Found {len(summary_files)} summary file(s) and {len(timestamp_files)} timestamp file(s)")
        
        # Process each summary file
        audio_timestamp_summaries = []
        
        for summary_file in summary_files:
            try:
                # Find corresponding timestamp file
                # Handle different summary file naming patterns
                summary_basename = Path(summary_file).stem
                
                # Try different patterns to find the matching timestamp file
                possible_timestamp_files = []
                
                # Pattern 1: Remove _summary suffix
                if summary_basename.endswith('_summary'):
                    base_name = summary_basename.replace('_summary', '')
                    possible_timestamp_files.append(f"{base_name}_timestamps.txt")
                
                # Pattern 2: Remove _transcribe_summary suffix
                if summary_basename.endswith('_transcribe_summary'):
                    base_name = summary_basename.replace('_transcribe_summary', '')
                    possible_timestamp_files.append(f"{base_name}_timestamps.txt")
                
                # Pattern 3: Look for any file ending with _timestamps.txt that starts with the same base
                # Extract the base name before any _summary or _transcribe_summary
                base_name = summary_basename
                for suffix in ['_transcribe_summary', '_summary']:
                    if base_name.endswith(suffix):
                        base_name = base_name.replace(suffix, '')
                        break
                
                possible_timestamp_files.append(f"{base_name}_timestamps.txt")
                
                # Find the first existing timestamp file
                timestamp_file = None
                for possible_file in possible_timestamp_files:
                    possible_path = os.path.join(self.text_dir, possible_file)
                    if os.path.exists(possible_path):
                        timestamp_file = possible_path
                        break
                
                if timestamp_file is None:
                    logger.warning(f"No timestamp file found for {os.path.basename(summary_file)}")
                    logger.warning(f"Looked for: {[os.path.basename(f) for f in possible_timestamp_files]}")
                    continue
                
                logger.info(f"\nProcessing: {os.path.basename(summary_file)}")
                
                # Create audio timestamp summary
                audio_summary_path = self.create_audio_timestamp_summary(
                    summary_file, 
                    timestamp_file
                )
                audio_timestamp_summaries.append(audio_summary_path)
                
                logger.info(f"  ✓ Created audio timestamp summary")
                
            except Exception as e:
                logger.error(f"  ✗ Error processing {os.path.basename(summary_file)}: {str(e)}")
                continue
        
        logger.info(f"\n=== Audio Timestamp Summary Complete ===")
        logger.info(f"Successfully created {len(audio_timestamp_summaries)} audio timestamp summary file(s)")
        
        return audio_timestamp_summaries

def create_audio_timestamp_summaries(text_dir="output_files/text", audio_dir="output_files/audio", summary_dir="output_files/text_summary"):
    """
    Convenience function to create audio timestamp summaries for all files
    
    Args:
        text_dir (str): Directory containing text files
        audio_dir (str): Directory containing audio files
        summary_dir (str): Directory to save summary files
        
    Returns:
        list: List of paths to created audio timestamp summary files
    """
    summarizer = AudioTimestampSummarizer(text_dir, audio_dir, summary_dir)
    return summarizer.process_all_files()

# Example usage and testing
def test_audio_timestamp_summary():
    """Test function to demonstrate audio timestamp summary creation"""
    try:
        # Initialize summarizer
        summarizer = AudioTimestampSummarizer()
        
        # Process all files
        audio_summaries = summarizer.process_all_files()
        
        if audio_summaries:
            logger.info("Audio timestamp summaries created:")
            for file_path in audio_summaries:
                logger.info(f"  - {os.path.basename(file_path)}")
        else:
            logger.info("No files found to process")
    
    except Exception as e:
        logger.error(f"Error in test: {str(e)}")

if __name__ == "__main__":
    # Run test when script is executed directly
    test_audio_timestamp_summary()
