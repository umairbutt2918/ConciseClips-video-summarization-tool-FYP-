import os
import logging
from transformers import pipeline
from pathlib import Path

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(message)s')
logger = logging.getLogger(__name__)

class TextSummarizer:
    """
    A class to summarize text files using BART Large CNN model
    """
    
    def __init__(self, text_dir="output_files/text", summary_dir="output_files/text_summary", summary_length=0.5, bart_model=None):
        """
        Initialize the TextSummarizer
        
        Args:
            text_dir (str): Directory containing text files to summarize
            summary_dir (str): Directory to save summary files
            summary_length (float): Summary length as percentage (0.1 = 10%, 0.5 = 50%, etc.)
            bart_model: Pre-loaded BART model (optional)
        """
        # Get the directory of this script
        self.base_dir = os.path.dirname(os.path.abspath(__file__))
        
        # Set directories relative to script location
        self.text_dir = os.path.join(self.base_dir, text_dir) if not os.path.isabs(text_dir) else text_dir
        self.summary_dir = os.path.join(self.base_dir, summary_dir) if not os.path.isabs(summary_dir) else summary_dir
        self.summary_length = summary_length
        
        # Use provided BART model or None
        self.summarizer = bart_model
        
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
    
    def load_summarizer(self):
        """Load BART summarization model (only if not provided)"""
        if self.summarizer is not None:
            logger.info("Using provided BART model")
            return
            
        try:
            logger.info("Loading BART Large CNN summarization model...")
            self.summarizer = pipeline("summarization", model="facebook/bart-large-cnn")
            logger.info("BART summarization model loaded successfully")
        except Exception as e:
            logger.error(f"Error loading BART model: {str(e)}")
            raise
    
    def read_transcription_file(self, file_path):
        """
        Read transcription file and extract text and word count
        
        Args:
            file_path (str): Path to the transcription file
            
        Returns:
            tuple: (text, total_words)
        """
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read().strip()
            
            # Extract word count from the end of file
            if content.endswith('total_words:'):
                # Handle case where only word count is present
                return "", 0
            
            # Split content and word count (handle timestamp format)
            if '\n\ntotal_words:' in content:
                # Split at total_words to get text and word count
                parts = content.rsplit('\n\ntotal_words:', 1)
                text = parts[0]
                try:
                    total_words = int(parts[1].strip())
                except ValueError:
                    total_words = len(text.split())
                
                # Remove timestamp section if present
                if '\n\n=== TIMESTAMPS ===' in text:
                    text = text.split('\n\n=== TIMESTAMPS ===')[0]
            else:
                # Fallback: count words manually
                text = content
                total_words = len(text.split())
            
            return text.strip(), total_words
            
        except Exception as e:
            logger.error(f"Error reading file {file_path}: {str(e)}")
            raise
    
    def calculate_summary_lengths(self, total_words):
        """
        Calculate max_length and min_length based on summary_length percentage
        
        Args:
            total_words (int): Total number of words in the text
            
        Returns:
            tuple: (max_length, min_length)
        """
        # Desired summary size in "word-equivalents"
        target_words = max(int(total_words * self.summary_length), 30)
        
        # Allow the model to generate up to the desired size but clamp to BART's limits
        max_length = max(50, min(target_words, 1024))
        
        # Ensure the minimum stays proportional to the maximum while remaining below it
        min_length = max(int(max_length * 0.5), 30)
        if min_length >= max_length:
            min_length = max(30, max_length - 10)
        
        return max_length, min_length
    
    def summarize_text(self, text, total_words):
        """
        Summarize text using BART model
        Handles long texts by chunking if necessary
        
        Args:
            text (str): Text to summarize
            total_words (int): Total number of words in the text
            
        Returns:
            str: Summarized text
        """
        if self.summarizer is None:
            raise ValueError("BART model not loaded. Call load_summarizer() first.")
        
        try:
            # Calculate summary lengths
            max_length, min_length = self.calculate_summary_lengths(total_words)
            
            logger.info(f"Summarizing text ({total_words} words)")
            logger.info(f"Target summary length: {int(total_words * self.summary_length)} words")
            logger.info(f"Using max_length: {max_length}, min_length: {min_length}")
            
            # BART has a maximum input token limit (~1024 tokens)
            # Estimate tokens: roughly 1 token per word, but be conservative
            # Use 800 tokens as safe limit to account for tokenization overhead
            MAX_INPUT_TOKENS = 800
            
            # Check if text needs to be chunked
            estimated_tokens = len(text.split())  # Rough estimate
            if estimated_tokens > MAX_INPUT_TOKENS:
                logger.info(f"Text is too long ({estimated_tokens} estimated tokens). Chunking into smaller pieces...")
                return self._summarize_long_text(text, max_length, min_length, MAX_INPUT_TOKENS)
            else:
                # Text is short enough, summarize directly
                result = self.summarizer(text, max_length=max_length, min_length=min_length, do_sample=False)
                summary = result[0]['summary_text']
                logger.info(f"Summary generated ({len(summary.split())} words)")
                return summary
            
        except Exception as e:
            logger.error(f"Error summarizing text: {str(e)}")
            # If error occurs and text is long, try chunking as fallback
            if len(text.split()) > 800:
                logger.info("Attempting to recover by chunking the text...")
                try:
                    return self._summarize_long_text(text, max_length, min_length, 800)
                except Exception as e2:
                    logger.error(f"Error in chunked summarization: {str(e2)}")
                    raise e
            raise
    
    def _summarize_long_text(self, text, max_length, min_length, max_input_tokens):
        """
        Summarize long text by chunking it into smaller pieces
        
        Args:
            text (str): Long text to summarize
            max_length (int): Maximum length for summary
            min_length (int): Minimum length for summary
            max_input_tokens (int): Maximum input tokens per chunk
            
        Returns:
            str: Combined summary of all chunks
        """
        # Split text into sentences
        sentences = text.split('. ')
        if len(sentences) == 1:
            # No sentence breaks, split by words
            words = text.split()
            chunk_size = max_input_tokens
            chunks = [' '.join(words[i:i+chunk_size]) for i in range(0, len(words), chunk_size)]
        else:
            # Build chunks from sentences
            chunks = []
            current_chunk = []
            current_size = 0
            
            for sentence in sentences:
                sentence_words = len(sentence.split())
                if current_size + sentence_words > max_input_tokens and current_chunk:
                    # Save current chunk and start new one
                    chunks.append('. '.join(current_chunk) + '.')
                    current_chunk = [sentence]
                    current_size = sentence_words
                else:
                    current_chunk.append(sentence)
                    current_size += sentence_words
            
            # Add last chunk
            if current_chunk:
                chunks.append('. '.join(current_chunk))
        
        logger.info(f"Split text into {len(chunks)} chunks for summarization")
        
        # Summarize each chunk
        chunk_summaries = []
        for i, chunk in enumerate(chunks, 1):
            try:
                logger.info(f"Summarizing chunk {i}/{len(chunks)} ({len(chunk.split())} words)...")
                # Use smaller max_length for chunks to keep total summary reasonable
                chunk_max = min(max_length, 200)  # Limit chunk summaries
                chunk_min = min(min_length, 50)
                
                result = self.summarizer(chunk, max_length=chunk_max, min_length=chunk_min, do_sample=False)
                chunk_summary = result[0]['summary_text']
                chunk_summaries.append(chunk_summary)
                logger.info(f"Chunk {i} summarized ({len(chunk_summary.split())} words)")
            except Exception as e:
                logger.warning(f"Error summarizing chunk {i}: {str(e)}. Skipping chunk.")
                continue
        
        if not chunk_summaries:
            raise ValueError("Failed to summarize any chunks")
        
        # Combine chunk summaries
        combined_summary = ' '.join(chunk_summaries)
        
        # If combined summary is still too long, summarize it again
        combined_words = len(combined_summary.split())
        if combined_words > max_length * 2:  # If much longer than target
            logger.info(f"Combined summary is long ({combined_words} words). Creating final summary...")
            result = self.summarizer(combined_summary, max_length=max_length, min_length=min_length, do_sample=False)
            final_summary = result[0]['summary_text']
            logger.info(f"Final summary generated ({len(final_summary.split())} words)")
            return final_summary
        
        logger.info(f"Combined summary generated ({combined_words} words)")
        return combined_summary
    
    def save_summary(self, summary, original_filename):
        """
        Save summary to text file
        
        Args:
            summary (str): Summarized text
            original_filename (str): Original transcription filename
            
        Returns:
            str: Path to the saved summary file
        """
        try:
            # Generate summary filename
            base_name = Path(original_filename).stem
            summary_filename = f"{base_name}_summary.txt"
            summary_path = os.path.join(self.summary_dir, summary_filename)
            
            # Count words in summary
            summary_words = summary.split()
            summary_word_count = len(summary_words)
            
            # Write summary to file with word count
            with open(summary_path, 'w', encoding='utf-8') as f:
                f.write(summary)
                f.write(f"\n\ntotal_words: {summary_word_count}")
            
            logger.info(f"Summary saved to: {summary_filename}")
            return summary_path
            
        except Exception as e:
            logger.error(f"Error saving summary: {str(e)}")
            raise
    
    def process_all_transcriptions(self):
        """
        Process all transcription files and create summaries
        
        Returns:
            list: List of paths to saved summary files
        """
        logger.info("=== Processing Transcription Files for Summarization ===")
        
        # Check if text directory exists
        if not os.path.exists(self.text_dir):
            logger.warning(f"Text directory not found: {self.text_dir}")
            return []
        
        # Get all transcription files
        transcription_files = []
        for file in os.listdir(self.text_dir):
            if file.endswith('_transcribe.txt'):
                transcription_files.append(os.path.join(self.text_dir, file))
        
        if not transcription_files:
            logger.info("No transcription files found in text directory.")
            return []
        
        logger.info(f"Found {len(transcription_files)} transcription file(s) to summarize:")
        for transcription_file in transcription_files:
            logger.info(f"  - {os.path.basename(transcription_file)}")
        
        # Load BART model if not already provided
        if self.summarizer is None:
            self.load_summarizer()
        
        # Process each transcription file
        summary_files = []
        
        for transcription_file in transcription_files:
            try:
                logger.info(f"\nProcessing: {os.path.basename(transcription_file)}")
                
                # Read transcription file
                text, total_words = self.read_transcription_file(transcription_file)
                
                if not text or total_words == 0:
                    logger.warning(f"  No text content found in {os.path.basename(transcription_file)}")
                    continue
                
                logger.info(f"  Text length: {total_words} words")
                logger.info(f"  Summary target: {int(total_words * self.summary_length)} words")
                
                # Summarize text
                summary = self.summarize_text(text, total_words)
                
                # Save summary
                summary_path = self.save_summary(summary, os.path.basename(transcription_file))
                summary_files.append(summary_path)
                
                # Show summary preview
                summary_preview = summary[:100]
                logger.info(f"  ✓ Summary preview: {summary_preview}...")
                
            except Exception as e:
                logger.error(f"  ✗ Error processing {os.path.basename(transcription_file)}: {str(e)}")
                continue
        
        logger.info(f"\n=== Summarization Complete ===")
        logger.info(f"Successfully created {len(summary_files)} summary file(s)")
        
        return summary_files

def summarize_transcriptions(text_dir="output_files/text", summary_length=0.5, bart_model=None):
    """
    Convenience function to summarize all transcription files
    
    Args:
        text_dir (str): Directory containing transcription files
        summary_length (float): Summary length as percentage (0.1 = 10%, 0.5 = 50%, etc.)
        bart_model: Pre-loaded BART model (optional)
        
    Returns:
        list: List of paths to saved summary files
    """
    summarizer = TextSummarizer(text_dir, summary_length, bart_model)
    return summarizer.process_all_transcriptions()

# Example usage and testing
def test_text_summarization():
    """Test function to demonstrate text summarization"""
    try:
        # Initialize summarizer with 50% summary length
        summarizer = TextSummarizer(summary_length=0.5)
        
        # Process all transcription files
        summary_files = summarizer.process_all_transcriptions()
        
        if summary_files:
            logger.info("Summary files created:")
            for file_path in summary_files:
                logger.info(f"  - {os.path.basename(file_path)}")
        else:
            logger.info("No transcription files found to summarize")
    
    except Exception as e:
        logger.error(f"Error in test: {str(e)}")

if __name__ == "__main__":
    # Run test when script is executed directly
    test_text_summarization()
