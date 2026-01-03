import torch
import whisper
from transformers import pipeline
import logging

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(message)s')
logger = logging.getLogger(__name__)

class VideoSummarizationModels:
    """
    A class to load AI models for video summarization:
    - BART for text summarization
    - ViT-GPT2 for image captioning
    - Whisper for speech-to-text
    """
    
    def __init__(self, device=None):
        """
        Initialize and load the models
        
        Args:
            device (str): Device to run models on ('cuda', 'cpu', or None for auto-detection)
        """
        self.device = device or ("cuda" if torch.cuda.is_available() else "cpu")
        logger.info(f"Using device: {self.device}")
        
        # Initialize model attributes
        self.summarizer = None
        self.image_captioner = None
        self.whisper_model = None
        
        # Load models
        self._load_models()
    
    def _load_models(self):
        """Load all required models"""
        try:
            logger.info("Loading BART summarization model...")
            self._load_bart_model()
            
            logger.info("Loading ViT-GPT2 image captioning model...")
            self._load_image_captioning_model()
            
            logger.info("Loading Whisper model...")
            self._load_whisper_model()
            
            logger.info("All models loaded successfully!")
            
        except Exception as e:
            logger.error(f"Error loading models: {str(e)}")
            raise
    
    def _load_bart_model(self):
        """Load BART model for text summarization"""
        try:
            self.summarizer = pipeline(
                "summarization",
                model="facebook/bart-large-cnn",
                device=0 if self.device == "cuda" else -1
            )
            logger.info("BART model loaded successfully")
        except Exception as e:
            logger.error(f"Error loading BART model: {str(e)}")
            raise
    
    def _load_image_captioning_model(self):
        """Load ViT-GPT2 model for image captioning"""
        try:
            self.image_captioner = pipeline(
                "image-to-text",
                model="nlpconnect/vit-gpt2-image-captioning",
                device=0 if self.device == "cuda" else -1
            )
            logger.info("ViT-GPT2 image captioning model loaded successfully")
        except Exception as e:
            logger.error(f"Error loading image captioning model: {str(e)}")
            raise
    
    def _load_whisper_model(self):
        """Load Whisper model for speech-to-text"""
        try:
            # Load Whisper model (using 'base' model for balance of speed and accuracy)
            self.whisper_model = whisper.load_model("base", device=self.device)
            logger.info("Whisper model loaded successfully")
        except Exception as e:
            logger.error(f"Error loading Whisper model: {str(e)}")
            raise
    
    def get_model_info(self):
        """Get information about loaded models"""
        return {
            "device": self.device,
            "models_loaded": {
                "bart_summarizer": self.summarizer is not None,
                "image_captioner": self.image_captioner is not None,
                "whisper": self.whisper_model is not None
            }
        }

if __name__ == "__main__":
    # Load models when script is executed directly
    try:
        models = VideoSummarizationModels()
        print("Model Information:")
        print(models.get_model_info())
        print("All models loaded successfully!")
    except Exception as e:
        print(f"Error loading models: {str(e)}")
