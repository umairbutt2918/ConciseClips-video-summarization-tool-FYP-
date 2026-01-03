"""
Script to download the Llama 3 8B QuizGen model from Hugging Face
"""
import os
from pathlib import Path

try:
    from huggingface_hub import hf_hub_download
    HF_HUB_AVAILABLE = True
except ImportError:
    HF_HUB_AVAILABLE = False
    print("huggingface_hub not installed. Install with: pip install huggingface_hub")
    print("\nAlternatively, you can manually download the model from:")
    print("https://huggingface.co/mradermacher/llama-3-8b-quizgen-instruct-GGUF")
    print("\nRecommended model: llama-3-8b-quizgen-instruct.Q4_K_S.gguf (4.8 GB)")

# Try to import tqdm for progress bar
try:
    from tqdm import tqdm
    TQDM_AVAILABLE = True
except ImportError:
    TQDM_AVAILABLE = False
    try:
        from huggingface_hub.utils import tqdm as hf_tqdm
        TQDM_AVAILABLE = True
        tqdm = hf_tqdm
    except ImportError:
        TQDM_AVAILABLE = False

def download_model(model_name="llama-3-8b-quizgen-instruct.Q4_K_S.gguf"):
    """
    Download the Llama model from Hugging Face
    
    Args:
        model_name: Name of the model file to download
                    Options: Q4_K_S (4.8GB, recommended), Q5_K_M (5.8GB), Q6_K (6.7GB)
    """
    if not HF_HUB_AVAILABLE:
        print("\nPlease install huggingface_hub first:")
        print("pip install huggingface_hub")
        return None
    
    # Create models directory if it doesn't exist
    models_dir = Path("models")
    models_dir.mkdir(exist_ok=True)
    
    model_path = models_dir / model_name
    
    # Check if model already exists
    if model_path.exists():
        print(f"Model already exists at: {model_path}")
        print(f"Size: {model_path.stat().st_size / (1024**3):.2f} GB")
        return str(model_path)
    
    print(f"Downloading {model_name} from Hugging Face...")
    print("This may take a while depending on your internet connection.")
    
    # Get model size info
    model_sizes = {
        "Q2_K": "3.3 GB",
        "Q3_K_S": "3.8 GB",
        "Q3_K_M": "4.1 GB",
        "Q3_K_L": "4.4 GB",
        "IQ4_XS": "4.6 GB",
        "Q4_K_S": "4.8 GB",
        "Q4_K_M": "5.0 GB",
        "Q5_K_S": "5.7 GB",
        "Q5_K_M": "5.8 GB",
        "Q6_K": "6.7 GB",
        "Q8_0": "8.6 GB",
        "f16": "16.2 GB"
    }
    
    size_info = "~4.8 GB"
    for key, size in model_sizes.items():
        if key in model_name:
            size_info = size
            break
    
    print(f"Model size: {size_info}")
    print()
    
    try:
        # Enable progress bar explicitly
        # huggingface_hub uses tqdm automatically, but we can ensure it's enabled
        from huggingface_hub.utils import disable_progress_bars, enable_progress_bars
        
        # Explicitly enable progress bars
        enable_progress_bars()
        
        print("Progress:")
        print("-" * 60)
        
        downloaded_path = hf_hub_download(
            repo_id="mradermacher/llama-3-8b-quizgen-instruct-GGUF",
            filename=model_name,
            local_dir=str(models_dir),
            force_download=False,  # Don't re-download if exists
            resume_download=True    # Resume if interrupted
        )
        
        print("-" * 60)
        
        print(f"\nModel downloaded successfully!")
        print(f"Location: {downloaded_path}")
        return downloaded_path
        
    except Exception as e:
        print(f"\nError downloading model: {str(e)}")
        print("\nYou can manually download from:")
        print("https://huggingface.co/mradermacher/llama-3-8b-quizgen-instruct-GGUF")
        print(f"\nSave it to: {model_path}")
        return None

if __name__ == "__main__":
    import sys
    
    # Default to Q4_K_S (recommended balance of size and quality)
    model_name = sys.argv[1] if len(sys.argv) > 1 else "llama-3-8b-quizgen-instruct.Q4_K_S.gguf"
    
    print("=" * 60)
    print("Llama 3 8B QuizGen Model Downloader")
    print("=" * 60)
    print(f"\nDownloading: {model_name}")
    print("\nAvailable models:")
    print("  - Q4_K_S (4.8 GB) - Fast, recommended")
    print("  - Q5_K_M (5.8 GB) - Better quality")
    print("  - Q6_K (6.7 GB) - Very good quality")
    print("\nUsage: python download_model.py [model_name]")
    print("=" * 60)
    
    result = download_model(model_name)
    
    if result:
        print(f"\n✓ Model ready at: {result}")
        print("\nYou can now use it with quiz_gen.py")
    else:
        print("\n✗ Download failed. Please download manually or check your connection.")

