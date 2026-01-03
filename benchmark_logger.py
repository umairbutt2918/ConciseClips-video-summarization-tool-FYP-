import os
import json
import time
import logging
from datetime import datetime
from contextlib import contextmanager
from functools import wraps
from typing import Dict, Any, Optional

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Create benchmarks directory if it doesn't exist
BENCHMARKS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "benchmarks")
os.makedirs(BENCHMARKS_DIR, exist_ok=True)

class BenchmarkLogger:
    """
    Structured logger for benchmarking video processing pipeline
    Logs video name, duration, total time, and per-stage timings
    """
    
    def __init__(self, video_name: str, video_duration: float, output_file: Optional[str] = None):
        """
        Initialize benchmark logger
        
        Args:
            video_name (str): Name of the video being processed
            video_duration (float): Duration of video in seconds
            output_file (str, optional): Custom output file path. If None, auto-generates.
        """
        self.video_name = video_name
        self.video_duration = video_duration
        self.video_duration_minutes = video_duration / 60
        
        # Initialize timing data
        self.start_time = time.time()
        self.stage_timings: Dict[str, float] = {}
        self.current_stage = None
        self.stage_start_time = None
        
        # Generate output file name if not provided
        if output_file is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            safe_name = "".join(c for c in video_name if c.isalnum() or c in (' ', '-', '_')).strip()
            safe_name = safe_name.replace(' ', '_')[:50]  # Limit length
            output_file = os.path.join(BENCHMARKS_DIR, f"baseline_{safe_name}_{timestamp}.json")
        
        self.output_file = output_file
        
        # Log initialization
        logger.info(f"Benchmark logger initialized for: {video_name}")
        logger.info(f"Video duration: {video_duration:.2f} seconds ({self.video_duration_minutes:.2f} minutes)")
        logger.info(f"Output file: {self.output_file}")
    
    @contextmanager
    def stage(self, stage_name: str):
        """
        Context manager for timing a processing stage
        
        Usage:
            with benchmark_logger.stage("Audio Extraction"):
                # code to time
                pass
        """
        self.start_stage(stage_name)
        try:
            yield
        finally:
            self.end_stage(stage_name)
    
    def start_stage(self, stage_name: str):
        """Start timing a stage"""
        if self.current_stage:
            logger.warning(f"Starting new stage '{stage_name}' while '{self.current_stage}' is still active. Ending previous stage.")
            self.end_stage(self.current_stage)
        
        self.current_stage = stage_name
        self.stage_start_time = time.time()
        logger.info(f"[TIMING] Starting stage: {stage_name}")
    
    def end_stage(self, stage_name: Optional[str] = None):
        """End timing a stage"""
        if stage_name is None:
            stage_name = self.current_stage
        
        if stage_name is None:
            logger.warning("Attempted to end stage but no stage is active")
            return
        
        if self.stage_start_time is None:
            logger.warning(f"Attempted to end stage '{stage_name}' but start time is not set")
            return
        
        elapsed = time.time() - self.stage_start_time
        self.stage_timings[stage_name] = elapsed
        
        logger.info(f"[TIMING] Completed stage: {stage_name} - {elapsed:.2f} seconds ({elapsed/60:.2f} minutes)")
        
        # Reset
        self.current_stage = None
        self.stage_start_time = None
    
    def log_custom_timing(self, stage_name: str, elapsed_time: float):
        """Log a custom timing (useful for stages already timed elsewhere)"""
        self.stage_timings[stage_name] = elapsed_time
        logger.info(f"[TIMING] Custom timing for '{stage_name}': {elapsed_time:.2f} seconds")
    
    def get_total_time(self) -> float:
        """Get total elapsed time since initialization"""
        return time.time() - self.start_time
    
    def save(self) -> Dict[str, Any]:
        """
        Save benchmark data to JSON file
        
        Returns:
            dict: The saved benchmark data
        """
        total_time = self.get_total_time()
        
        # End current stage if active
        if self.current_stage:
            self.end_stage()
        
        benchmark_data = {
            'video_name': self.video_name,
            'video_duration_seconds': self.video_duration,
            'video_duration_minutes': self.video_duration_minutes,
            'total_processing_time_seconds': total_time,
            'total_processing_time_minutes': total_time / 60,
            'processing_ratio': total_time / self.video_duration if self.video_duration > 0 else 0,
            'timestamp': datetime.now().isoformat(),
            'stage_timings': self.stage_timings,
            'stage_timings_minutes': {k: v / 60 for k, v in self.stage_timings.items()}
        }
        
        # Save to file
        try:
            with open(self.output_file, 'w', encoding='utf-8') as f:
                json.dump(benchmark_data, f, indent=2, ensure_ascii=False)
            
            logger.info(f"Benchmark data saved to: {self.output_file}")
            logger.info(f"Total processing time: {total_time:.2f} seconds ({total_time/60:.2f} minutes)")
            logger.info(f"Processing ratio: {benchmark_data['processing_ratio']:.2f}x (processing time / video duration)")
            
        except Exception as e:
            logger.error(f"Error saving benchmark data: {str(e)}")
            raise
        
        return benchmark_data
    
    def get_summary(self) -> str:
        """Get a human-readable summary of the benchmark"""
        total_time = self.get_total_time()
        
        summary_lines = [
            f"=== Benchmark Summary for: {self.video_name} ===",
            f"Video Duration: {self.video_duration:.2f} seconds ({self.video_duration_minutes:.2f} minutes)",
            f"Total Processing Time: {total_time:.2f} seconds ({total_time/60:.2f} minutes)",
            f"Processing Ratio: {total_time / self.video_duration:.2f}x",
            "",
            "Stage Timings:"
        ]
        
        for stage, timing in self.stage_timings.items():
            percentage = (timing / total_time * 100) if total_time > 0 else 0
            summary_lines.append(f"  - {stage}: {timing:.2f}s ({timing/60:.2f} min) - {percentage:.1f}%")
        
        return "\n".join(summary_lines)


def timing_decorator(stage_name: str):
    """
    Decorator for timing functions
    
    Usage:
        @timing_decorator("Model Loading")
        def load_models():
            # code
            pass
    """
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            start = time.time()
            logger.info(f"[TIMING] Starting: {stage_name}")
            try:
                result = func(*args, **kwargs)
                elapsed = time.time() - start
                logger.info(f"[TIMING] Completed: {stage_name} - {elapsed:.2f} seconds")
                return result
            except Exception as e:
                elapsed = time.time() - start
                logger.error(f"[TIMING] Failed: {stage_name} - {elapsed:.2f} seconds - Error: {str(e)}")
                raise
        return wrapper
    return decorator


def get_video_duration(video_path: str) -> float:
    """
    Get video duration in seconds using MoviePy
    
    Args:
        video_path (str): Path to video file
        
    Returns:
        float: Duration in seconds
    """
    try:
        from moviepy.editor import VideoFileClip
        clip = VideoFileClip(video_path)
        duration = clip.duration
        clip.close()
        return duration
    except Exception as e:
        logger.warning(f"Could not get video duration using MoviePy: {str(e)}")
        # Fallback: try using ffprobe if available
        try:
            import subprocess
            import json
            result = subprocess.run(
                ['ffprobe', '-v', 'quiet', '-print_format', 'json', '-show_format', video_path],
                capture_output=True,
                text=True
            )
            if result.returncode == 0:
                data = json.loads(result.stdout)
                duration = float(data['format'].get('duration', 0))
                return duration
        except:
            pass
        
        logger.error(f"Could not determine video duration for: {video_path}")
        return 0.0






