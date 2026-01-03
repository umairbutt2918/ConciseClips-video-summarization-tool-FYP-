import os
import yt_dlp
import logging
from pathlib import Path

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Get the directory of this script
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
VIDEO_BENCHMARK_DIR = os.path.join(BASE_DIR, "video_benchmark")
LINK_FILE = os.path.join(BASE_DIR, "link_video_benchmark.txt")

# Ensure the video_benchmark folder exists
os.makedirs(VIDEO_BENCHMARK_DIR, exist_ok=True)

def sanitize_filename(filename):
    """Sanitize filename by removing special characters"""
    # Remove or replace problematic characters
    replacements = {
        '？': '?',
        '｜': '|',
        '：': ':',
        '，': ',',
        '。': '.',
        '！': '!',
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
    
    sanitized = filename
    for old_char, new_char in replacements.items():
        sanitized = sanitized.replace(old_char, new_char)
    
    # Remove any remaining non-ASCII characters
    sanitized = ''.join(c for c in sanitized if c.isprintable() or c in (' ', '-', '_', '.'))
    
    # Replace multiple spaces/underscores with single underscore
    import re
    sanitized = re.sub(r'[_\s]+', '_', sanitized)
    sanitized = sanitized.strip('_.')
    
    if not sanitized:
        sanitized = 'video'
    
    return sanitized

def download_youtube_video(youtube_url, output_dir=VIDEO_BENCHMARK_DIR):
    """
    Downloads a YouTube video to the specified output directory
    
    Args:
        youtube_url (str): YouTube video URL
        output_dir (str): Directory to save the video
        
    Returns:
        dict: Video information including file path, title, and duration
    """
    try:
        logger.info(f"Downloading video from: {youtube_url}")
        
        # Set up options for yt_dlp
        ydl_opts = {
            "format": "bestvideo+bestaudio/best",  # Best quality video & audio
            "outtmpl": os.path.join(output_dir, "%(title)s.%(ext)s"),  # Save to video_benchmark
            "merge_output_format": "mp4",  # Ensure MP4 format
            "noprogress": False,  # Enable progress reporting
            "quiet": False,  # Show progress
            "no_warnings": False,
        }
        
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            # Extract info first to get metadata
            info = ydl.extract_info(youtube_url, download=False)
            title = info.get('title', 'video')
            duration = info.get('duration', 0)  # Duration in seconds
            
            logger.info(f"Video title: {title}")
            logger.info(f"Video duration: {duration} seconds ({duration/60:.2f} minutes)")
            
            # Download the video
            result = ydl.extract_info(youtube_url, download=True)
            
            # Get the downloaded file path
            if 'requested_downloads' in result and result['requested_downloads']:
                filepath = result['requested_downloads'][0].get('filepath')
            else:
                # Fallback: build expected path
                safe_title = sanitize_filename(title)
                filepath = os.path.join(output_dir, f"{safe_title}.mp4")
            
            # Verify file exists
            if not os.path.exists(filepath):
                # Try to find the file with different extensions
                base_name = Path(filepath).stem
                for ext in ['.mp4', '.webm', '.mkv']:
                    potential_path = os.path.join(output_dir, f"{base_name}{ext}")
                    if os.path.exists(potential_path):
                        filepath = potential_path
                        break
            
            logger.info(f"Downloaded to: {filepath}")
            
            return {
                'filepath': filepath,
                'title': title,
                'duration': duration,
                'duration_minutes': duration / 60,
                'url': youtube_url
            }
            
    except Exception as e:
        logger.error(f"Error downloading video {youtube_url}: {str(e)}")
        raise

def read_video_links(link_file=LINK_FILE):
    """
    Read YouTube URLs from the link file
    
    Args:
        link_file (str): Path to the file containing YouTube URLs
        
    Returns:
        list: List of YouTube URLs
    """
    urls = []
    
    if not os.path.exists(link_file):
        logger.error(f"Link file not found: {link_file}")
        return urls
    
    try:
        with open(link_file, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                # Skip empty lines and comments
                if line and not line.startswith('#'):
                    # Validate YouTube URL
                    if 'youtube.com' in line or 'youtu.be' in line:
                        urls.append(line)
                    else:
                        logger.warning(f"Skipping invalid URL: {line}")
        
        logger.info(f"Found {len(urls)} valid YouTube URLs in {link_file}")
        return urls
        
    except Exception as e:
        logger.error(f"Error reading link file: {str(e)}")
        raise

def main():
    """Main function to download all videos from link file"""
    logger.info("=== YouTube Video Benchmark Downloader ===")
    logger.info(f"Link file: {LINK_FILE}")
    logger.info(f"Output directory: {VIDEO_BENCHMARK_DIR}")
    
    # Read URLs from file
    urls = read_video_links()
    
    if not urls:
        logger.error("No valid URLs found in link file. Exiting.")
        return
    
    # Download each video
    downloaded_videos = []
    failed_downloads = []
    
    for i, url in enumerate(urls, 1):
        try:
            logger.info(f"\n[{i}/{len(urls)}] Processing URL: {url}")
            video_info = download_youtube_video(url, VIDEO_BENCHMARK_DIR)
            downloaded_videos.append(video_info)
            logger.info(f"✓ Successfully downloaded: {video_info['title']}")
        except Exception as e:
            logger.error(f"✗ Failed to download: {url} - {str(e)}")
            failed_downloads.append({'url': url, 'error': str(e)})
    
    # Summary
    logger.info("\n=== Download Summary ===")
    logger.info(f"Total URLs: {len(urls)}")
    logger.info(f"Successfully downloaded: {len(downloaded_videos)}")
    logger.info(f"Failed: {len(failed_downloads)}")
    
    if downloaded_videos:
        logger.info("\nDownloaded videos:")
        for video in downloaded_videos:
            logger.info(f"  - {video['title']} ({video['duration_minutes']:.2f} min)")
    
    if failed_downloads:
        logger.warning("\nFailed downloads:")
        for failed in failed_downloads:
            logger.warning(f"  - {failed['url']}: {failed['error']}")
    
    logger.info(f"\nAll videos saved to: {VIDEO_BENCHMARK_DIR}")
    return downloaded_videos

if __name__ == "__main__":
    main()






