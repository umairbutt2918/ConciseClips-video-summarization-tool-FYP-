import os
import logging
from pathlib import Path

import librosa
import soundfile as sf
import whisper
import torch

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(message)s')
logger = logging.getLogger(__name__)

class TextExtractor:
    """
    A class to transcribe audio files using Whisper and save transcriptions
    """
    
    def __init__(self, audio_dir="output_files/audio", text_dir="output_files/text", whisper_model=None):
        """
        Initialize the TextExtractor
        
        Args:
            audio_dir (str): Directory containing audio files
            text_dir (str): Directory to save transcriptions
            whisper_model: Pre-loaded Whisper model (optional)
        """
        # Get the directory of this script
        self.base_dir = os.path.dirname(os.path.abspath(__file__))
        
        # Set directories relative to script location
        self.audio_dir = os.path.join(self.base_dir, audio_dir) if not os.path.isabs(audio_dir) else audio_dir
        self.text_dir = os.path.join(self.base_dir, text_dir) if not os.path.isabs(text_dir) else text_dir
        
        # Use provided Whisper model or None
        self.whisper_model = whisper_model
        
        # Create output directory if it doesn't exist
        self._create_output_directory()
    
    def fix_audio_file(self, audio_path):
        """
        Fix audio file if it has issues (resample, normalize, etc.)
        
        Args:
            audio_path (str): Path to the audio file
            
        Returns:
            str: Path to the fixed audio file (or original if no fix needed)
        """
        try:
            logger.info(f"Checking audio file: {os.path.basename(audio_path)}")
            
            # Load audio with librosa
            audio_data, sample_rate = librosa.load(audio_path, sr=None)
            
            # Check for issues
            if len(audio_data) == 0:
                raise ValueError("Audio file is empty")
            
            # Normalize audio
            if audio_data.max() > 0:
                audio_data = audio_data / audio_data.max()
            
            # Resample to 16kHz if needed (Whisper works best with 16kHz)
            if sample_rate != 16000:
                logger.info(f"Resampling from {sample_rate}Hz to 16000Hz")
                audio_data = librosa.resample(audio_data, orig_sr=sample_rate, target_sr=16000)
                sample_rate = 16000
            
            # Create fixed audio file
            fixed_path = audio_path.replace('.wav', '_fixed.wav')
            sf.write(fixed_path, audio_data, sample_rate)
            
            logger.info(f"Audio file fixed and saved to: {os.path.basename(fixed_path)}")
            return fixed_path
            
        except Exception as e:
            logger.warning(f"Could not fix audio file: {str(e)}")
            return audio_path
    
    def _create_output_directory(self):
        """Create output directory if it doesn't exist"""
        try:
            if not os.path.exists(self.text_dir):
                os.makedirs(self.text_dir)
                logger.info(f"Created text output directory: {self.text_dir}")
            else:
                logger.info(f"Text output directory exists: {self.text_dir}")
        except Exception as e:
            logger.error(f"Error creating output directory: {str(e)}")
            raise
    
    def load_whisper_model(self, model_size="base"):
        """Load Whisper model for transcription (only if not provided).

        Prefer CUDA GPU when available, with safe CPU fallback.
        """
        if self.whisper_model is not None:
            logger.info("Using provided Whisper model")
            return
            
        try:
            if torch.cuda.is_available():
                logger.info(f"Loading Whisper model ({model_size}) on CUDA GPU...")
                self.whisper_model = whisper.load_model(model_size, device="cuda")
                logger.info("Whisper model loaded successfully on CUDA")
            else:
                logger.info(f"CUDA not available; loading Whisper model ({model_size}) on CPU...")
                self.whisper_model = whisper.load_model(model_size, device="cpu")
                logger.info("Whisper model loaded successfully on CPU")
        except Exception as e:
            logger.error(f"Error loading Whisper model: {str(e)}")
            raise
    
    def transcribe_audio(self, audio_path, language=None):
        """
        Transcribe a single audio file
        
        Args:
            audio_path (str): Path to the audio file
            language (str): Language code (optional, auto-detect if None)
            
        Returns:
            dict: Transcription result with text and segments
        """
        if self.whisper_model is None:
            raise ValueError("Whisper model not loaded. Call load_whisper_model() first.")
        
        try:
            logger.info(f"Transcribing: {os.path.basename(audio_path)}")

            # Try to fix audio file first
            fixed_audio_path = self.fix_audio_file(audio_path)

            # Decide fp16 based on current device
            try:
                model_device = next(self.whisper_model.parameters()).device
                use_fp16 = (model_device.type == "cuda")
            except Exception:
                model_device = torch.device("cpu")
                use_fp16 = False

            # Transcribe audio with error handling
            result = self.whisper_model.transcribe(
                fixed_audio_path,
                language=language,
                verbose=False,
                fp16=use_fp16,
                condition_on_previous_text=False  # Reduce complexity
            )
            
            logger.info(f"Transcription completed for {os.path.basename(audio_path)}")
            return result
            
        except Exception as e:
            logger.error(f"Error transcribing {os.path.basename(audio_path)}: {str(e)}")
            # Try with CPU fallback
            logger.info("Attempting CPU fallback...")
            try:
                import torch
                original_device = next(self.whisper_model.parameters()).device
                self.whisper_model = self.whisper_model.cpu()
                
                result = self.whisper_model.transcribe(
                    audio_path,
                    language=language,
                    verbose=False,
                    fp16=False
                )
                
                # Move model back to original device
                self.whisper_model = self.whisper_model.to(original_device)
                
                logger.info(f"CPU transcription completed for {os.path.basename(audio_path)}")
                return result
                
            except Exception as cpu_error:
                logger.error(f"CPU fallback also failed: {str(cpu_error)}")
                raise
    
    def save_transcription(self, transcription_result, audio_filename, output_filename=None):
        """
        Save transcription to text file
        
        Args:
            transcription_result (dict): Result from transcribe_audio()
            audio_filename (str): Original audio filename
            output_filename (str): Custom output filename (optional)
            
        Returns:
            str: Path to the saved transcription file
        """
        try:
            # Generate output filename if not provided
            if output_filename is None:
                audio_name = Path(audio_filename).stem
                output_filename = f"{audio_name}_transcribe.txt"
            
            # Create full output path
            output_path = os.path.join(self.text_dir, output_filename)
            
            # Extract text from transcription result
            text = transcription_result.get('text', '')
            language = transcription_result.get('language', 'unknown')
            
            # Count words
            words = text.split()
            total_words = len(words)
            
            # Write transcription text with word count
            with open(output_path, 'w', encoding='utf-8') as f:
                f.write(text)
                f.write(f"\n\ntotal_words: {total_words}")
            
            logger.info(f"Transcription saved to: {output_filename}")
            return output_path
            
        except Exception as e:
            logger.error(f"Error saving transcription: {str(e)}")
            raise
    
    def save_timestamps(self, transcription_result, audio_filename, output_filename=None):
        """
        Save timestamps to text file
        
        Args:
            transcription_result (dict): Result from transcribe_audio()
            audio_filename (str): Original audio filename
            output_filename (str): Custom output filename (optional)
            
        Returns:
            str: Path to the saved timestamp file
        """
        try:
            # Generate output filename if not provided
            if output_filename is None:
                audio_name = Path(audio_filename).stem
                output_filename = f"{audio_name}_timestamps.txt"
            
            # Create full output path
            output_path = os.path.join(self.text_dir, output_filename)
            
            # Extract segments from transcription result
            segments = transcription_result.get('segments', [])
            
            # Write timestamps to file
            with open(output_path, 'w', encoding='utf-8') as f:
                f.write("=== TIMESTAMPS ===\n\n")
                
                for segment in segments:
                    start_time = segment.get('start', 0)
                    end_time = segment.get('end', 0)
                    text = segment.get('text', '').strip()
                    
                    # Format timestamp as MM:SS
                    start_formatted = f"{int(start_time//60):02d}:{int(start_time%60):02d}"
                    end_formatted = f"{int(end_time//60):02d}:{int(end_time%60):02d}"
                    
                    f.write(f"[{start_formatted} - {end_formatted}] {text}\n")
            
            logger.info(f"Timestamps saved to: {output_filename}")
            return output_path
            
        except Exception as e:
            logger.error(f"Error saving timestamps: {str(e)}")
            raise
    
    def process_all_audio_files(self, language=None):
        """
        Process all audio files in the audio directory
        
        Args:
            language (str): Language code (optional, auto-detect if None)
            
        Returns:
            list: List of paths to saved transcription files
        """
        logger.info("=== Processing Audio Files for Transcription ===")
        
        # Check if audio directory exists
        if not os.path.exists(self.audio_dir):
            logger.warning(f"Audio directory not found: {self.audio_dir}")
            return []
        
        # Get all audio files
        audio_extensions = ['.wav', '.mp3', '.m4a', '.flac', '.aac', '.ogg']
        audio_files = []
        
        for file in os.listdir(self.audio_dir):
            if any(file.lower().endswith(ext) for ext in audio_extensions):
                audio_files.append(os.path.join(self.audio_dir, file))
        
        if not audio_files:
            logger.info("No audio files found in audio directory.")
            logger.info("Supported formats: WAV, MP3, M4A, FLAC, AAC, OGG")
            return []
        
        logger.info(f"Found {len(audio_files)} audio file(s) to transcribe:")
        for audio_file in audio_files:
            logger.info(f"  - {os.path.basename(audio_file)}")
        
        # Load Whisper model if not already provided
        if self.whisper_model is None:
            self.load_whisper_model()
        
        # Process each audio file
        transcription_files = []
        
        for audio_file in audio_files:
            try:
                logger.info(f"\nProcessing: {os.path.basename(audio_file)}")
                
                # Transcribe audio
                transcription_result = self.transcribe_audio(audio_file, language)
                
                # Save transcription
                transcription_path = self.save_transcription(
                    transcription_result, 
                    os.path.basename(audio_file)
                )
                transcription_files.append(transcription_path)
                
                # Save timestamps
                timestamp_path = self.save_timestamps(
                    transcription_result, 
                    os.path.basename(audio_file)
                )
                
                # Show transcription preview
                text_preview = transcription_result.get('text', '')[:100]
                logger.info(f"  ✓ Transcription preview: {text_preview}...")
                
            except Exception as e:
                logger.error(f"  ✗ Error processing {os.path.basename(audio_file)}: {str(e)}")
                continue
        
        logger.info(f"\n=== Transcription Complete ===")
        logger.info(f"Successfully transcribed {len(transcription_files)} audio file(s)")
        
        return transcription_files

def transcribe_audio_files(audio_dir="output_files/audio", text_dir="output_files/text", whisper_model=None, language=None):
    """
    Convenience function to transcribe all audio files
    
    Args:
        audio_dir (str): Directory containing audio files
        text_dir (str): Directory to save transcriptions
        whisper_model: Pre-loaded Whisper model (optional)
        language (str): Language code (optional)
        
    Returns:
        list: List of paths to saved transcription files
    """
    extractor = TextExtractor(audio_dir, text_dir, whisper_model)
    return extractor.process_all_audio_files(language)

# Example usage and testing
def test_text_extraction():
    """Test function to demonstrate text extraction"""
    try:
        # Initialize extractor
        extractor = TextExtractor()
        
        # Process all audio files
        transcription_files = extractor.process_all_audio_files()
        
        if transcription_files:
            logger.info("Transcription files created:")
            for file_path in transcription_files:
                logger.info(f"  - {os.path.basename(file_path)}")
        else:
            logger.info("No audio files found to transcribe")
    
    except Exception as e:
        logger.error(f"Error in test: {str(e)}")

if __name__ == "__main__":
    # Run test when script is executed directly
    test_text_extraction()
