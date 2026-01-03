Step 1: Install Required Dependencies
You'll need to install llama-cpp-python:
pip install llama-cpp-python
For GPU support (if you have CUDA): (Not yet downloaded)
pip install llama-cpp-python --extra-index-url https://abetlen.github.io/llama-cpp-python/whl/cu121


run python video_download.py for video download
run python main.py

for evaluation
cd evaluation
cd visiocity.github.io
python run_visiocity_evaluation.py

python 3.12.8

pip install torch numpy opencv-python pillow moviepymoviepy==1.0.3 tqdm transformers==4.49.0 sentencepiece git+https://github.com/openai/whisper.git yt-dlp pydub SpeechRecognition ffmpeg-python


i installed or just install the requirements.txt file:
if no CUDA install this
pip install --index-url https://download.pytorch.org/whl/cu124 torch torchvision torchaudio

pip install -U transformers==4.49.0 sentencepiece more-itertools tiktoken tqdm opencv-python pillow moviepy==1.0.3 yt-dlp pydub SpeechRecognition ffmpeg-python flask flask-cors sqlalchemy

pip install git+https://github.com/openai/whisper.git





# 0) Start a NEW PowerShell window to clear state
# If "(base)" appears, disable auto-activation (optional):
conda config --set auto_activate_base false

# If base is still active, fully deactivate it
conda deactivate
conda deactivate

# 1) Go to your project
cd "D:\Claude Final - Copy from desktop"

# 2) Remove the old venv (it was copied across drives; safer to recreate)
if (Test-Path .\.venv) { Remove-Item -Recurse -Force .\.venv }

# 3) Create a fresh venv (Python 3.10/3.11 recommended on Windows)
py -3.10 -m venv .venv
# If that fails, try: python -m venv .venv

# 4) Activate ONLY the venv (no '(base)' should be present)
.\.venv\Scripts\Activate.ps1

# 5) Upgrade tooling
python -V
pip install -U pip setuptools wheel

# 6) Ensure no conflicting packages
pip uninstall -y torch torchvision torchaudio torch-directml

# 7) Install GPU PyTorch (CUDA 12.4 wheel works with driver "CUDA Version: 13.0")
pip install --index-url https://download.pytorch.org/whl/cu124 torch torchvision torchaudio (this is 4 GB in total)


for llama quiz gen.
To limit GPU usage, you can set an env var before running:
set LLAMA_N_GPU_LAYERS=40