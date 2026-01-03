# check_cuda.py

def main():
    try:
        import torch
        cuda_available = torch.cuda.is_available()
        device_count = torch.cuda.device_count()

        print(f"PyTorch CUDA available: {cuda_available}")
        print(f"CUDA device count: {device_count}")

        if cuda_available and device_count > 0:
            for i in range(device_count):
                name = torch.cuda.get_device_name(i)
                print(f"Device {i}: {name}")
        else:
            print("No CUDA devices detected. Check your GPU drivers and CUDA toolkit.")
    except ImportError:
        print("PyTorch is not installed. Run: pip install torch --index-url https://download.pytorch.org/whl/cu121")

if __name__ == "__main__":
    main()