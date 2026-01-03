import os
import yt_dlp

# Get the directory of this script
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
VIDEO_DIR = os.path.join(BASE_DIR, "input_videos")

# Ensure the input_videos folder exists
os.makedirs(VIDEO_DIR, exist_ok=True)

def download_youtube_video(youtube_url, progress_callback=None):
    """Downloads a YouTube video inside input_videos folder"""
    try:
        # Set up options for yt_dlp
        ydl_opts = {
            "format": "bestvideo+bestaudio/best",  # Best quality video & audio
            "outtmpl": os.path.join(VIDEO_DIR, "%(title)s.%(ext)s"),  # Save inside input_videos
            "merge_output_format": "mp4",  # Ensure MP4 format
            "noprogress": False,  # Enable progress reporting
            "progress_hooks": [],  # Will be set if callback provided
        }
        
        # Add progress hook if callback is provided
        if progress_callback:
            ydl_opts['progress_hooks'] = [progress_callback]

        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            result = ydl.extract_info(youtube_url, download=True)
            
            # Return the downloaded file path
            if 'requested_downloads' in result and result['requested_downloads']:
                return result['requested_downloads'][0].get('filepath')
            else:
                # Fallback to building expected path
                title = result.get('title') or 'video'
                safe_title = "".join(c for c in title if c.isalnum() or c in (' ', '-', '_')).rstrip()
                return os.path.join(VIDEO_DIR, f"{safe_title}.mp4")

        print("\nDownload Complete! Check the input_videos folder.")
        return True
    except Exception as e:
        print(f"\nError: {e}")
        raise e

def sanitize_unicode(text):
    """Remove or replace problematic Unicode characters"""
    if not text:
        return text
    
    # Ensure we're working with a string
    if isinstance(text, bytes):
        try:
            text = text.decode('utf-8')
        except:
            text = str(text)
    
    # Replace common problematic Unicode characters
    replacements = {
        '\u274c': '[X]',  # ❌
        '\u2705': '[OK]',  # ✅
        '\u26a0': '[!]',  # ⚠️
        '\u2139': '[i]',  # ℹ️
        '\u2714': '[✓]',  # ✔️
        '\u2716': '[✗]',  # ✖️
    }
    
    for unicode_char, replacement in replacements.items():
        text = text.replace(unicode_char, replacement)
    
    # Remove any remaining non-ASCII characters that might cause issues
    try:
        return text.encode('ascii', 'ignore').decode('ascii')
    except:
        return str(text)

def create_progress_callback(progress_storage):
    """Create a progress callback that stores progress in a shared dictionary"""
    def progress_hook(d):
        try:
            # Debug: Print all available keys to understand the structure
            print(f"Progress hook received: {d}")
            
            if d['status'] == 'downloading':
                # Handle fragment-based downloads
                if 'fragment_index' in d and 'fragment_count' in d:
                    # Calculate progress based on fragments
                    fragment_progress = (d['fragment_index'] / d['fragment_count']) * 100
                    
                    # If we have bytes info for current fragment, add that too
                    if 'total_bytes' in d and d['total_bytes'] and 'downloaded_bytes' in d:
                        fragment_bytes_progress = (d['downloaded_bytes'] / d['total_bytes']) * (100 / d['fragment_count'])
                        total_progress = fragment_progress + fragment_bytes_progress
                    else:
                        total_progress = fragment_progress
                    
                    progress_storage['progress'] = min(total_progress, 100)
                    status_text = f"Downloading fragment {d['fragment_index']}/{d['fragment_count']}... {progress_storage['progress']:.1f}%"
                    progress_storage['status'] = sanitize_unicode(status_text)
                    
                elif 'total_bytes' in d and d['total_bytes']:
                    # Handle non-fragment downloads
                    percent = (d['downloaded_bytes'] / d['total_bytes']) * 100
                    progress_storage['progress'] = min(percent, 100)
                    status_text = f"Downloading... {progress_storage['progress']:.1f}%"
                    progress_storage['status'] = sanitize_unicode(status_text)
                else:
                    progress_storage['status'] = "Downloading..."
                    
            elif d['status'] == 'finished':
                progress_storage['progress'] = 100
                progress_storage['status'] = "Processing video..."
            elif d['status'] == 'error':
                error_text = f"Error: {d.get('error', 'Unknown error')}"
                progress_storage['status'] = sanitize_unicode(error_text)
        except Exception as e:
            # If there's any error in progress handling, just set a safe status
            progress_storage['status'] = "Downloading..."
            print(f"Progress callback error: {e}")
    
    return progress_hook

if __name__ == "__main__":
    # Get YouTube URL from the user
    youtube_url = input("Enter YouTube video URL: ").strip()
    if youtube_url:
        download_youtube_video(youtube_url)
    else:
        print("⚠️ Please enter a valid YouTube URL.")
