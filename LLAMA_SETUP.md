# Llama Model Setup Guide

This project uses a local Llama 3 8B model for quiz generation instead of OpenAI.

## Step 1: Install Dependencies

Make sure you have `llama-cpp-python` installed:

```bash
pip install llama-cpp-python
```

For GPU support (if you have CUDA):
```bash
pip install llama-cpp-python --extra-index-url https://abetlen.github.io/llama-cpp-python/whl/cu121
```

## Step 2: Download the Model

Run the download script:

```bash
python download_model.py
```

This will download the recommended model (Q4_K_S, 4.8 GB) by default.

### Available Models

You can specify a different model:

```bash
python download_model.py llama-3-8b-quizgen-instruct.Q5_K_M.gguf
```

Available options:
- **Q4_K_S** (4.8 GB) - Fast, recommended ⭐
- **Q5_K_M** (5.8 GB) - Better quality
- **Q6_K** (6.7 GB) - Very good quality
- **Q8_0** (8.6 GB) - Best quality, slower

### Manual Download

If the script doesn't work, download manually from:
https://huggingface.co/mradermacher/llama-3-8b-quizgen-instruct-GGUF

Save the `.gguf` file to the `models/` directory.

## Step 3: Configuration (Optional)

You can set environment variables to customize the model:

```bash
# Set custom model path
export LLAMA_MODEL_PATH="./models/llama-3-8b-quizgen-instruct.Q5_K_M.gguf"

# Set number of CPU threads (default: 4)
export LLAMA_N_THREADS=8
```

Or create a `.env` file:
```
LLAMA_MODEL_PATH=./models/llama-3-8b-quizgen-instruct.Q4_K_S.gguf
LLAMA_N_THREADS=4
```

## Step 4: Test the Setup

The model will be automatically loaded when you first generate a quiz. The first load may take a few seconds, but subsequent requests will be faster.

## Troubleshooting

### Model not found error
- Make sure the model file is in the `models/` directory
- Check that the filename matches exactly (case-sensitive)
- Run `python download_model.py` to download it

### Import error for llama_cpp
- Make sure `llama-cpp-python` is installed: `pip install llama-cpp-python`
- Try reinstalling: `pip uninstall llama-cpp-python && pip install llama-cpp-python`

### Out of memory errors
- Use a smaller quantized model (Q4_K_S instead of Q6_K)
- Reduce `LLAMA_N_THREADS` if using CPU
- Close other applications to free up RAM

### Slow generation
- Use a smaller model (Q4_K_S is faster than Q6_K)
- Enable GPU support if available
- Reduce the number of questions generated

## Model Information

- **Base Model**: Llama 3 8B
- **Fine-tuned for**: Quiz generation
- **Format**: GGUF (quantized)
- **Source**: https://huggingface.co/mradermacher/llama-3-8b-quizgen-instruct-GGUF

## Notes

- The model is loaded once and reused for all requests (singleton pattern)
- First generation may be slower due to model loading
- The model requires ~6-8 GB RAM for Q4_K_S quant
- GPU support can significantly speed up generation








