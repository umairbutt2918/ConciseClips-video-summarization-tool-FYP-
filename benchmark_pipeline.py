import os
import sys
import json
import logging
from pathlib import Path
from benchmark_logger import BenchmarkLogger, get_video_duration
import shutil

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Directories
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
VIDEO_BENCHMARK_DIR = os.path.join(BASE_DIR, "video_benchmark")
INPUT_VIDEOS_DIR = os.path.join(BASE_DIR, "input_videos")
BENCHMARKS_DIR = os.path.join(BASE_DIR, "benchmarks")
RESULTS_FILE = os.path.join(BENCHMARKS_DIR, "baseline_results.json")

# Ensure directories exist
os.makedirs(BENCHMARKS_DIR, exist_ok=True)
os.makedirs(INPUT_VIDEOS_DIR, exist_ok=True)

def get_video_files(video_dir=VIDEO_BENCHMARK_DIR):
    """
    Get all video files from the benchmark directory
    
    Args:
        video_dir (str): Directory containing benchmark videos
        
    Returns:
        list: List of video file paths
    """
    if not os.path.exists(video_dir):
        logger.error(f"Video benchmark directory not found: {video_dir}")
        return []
    
    video_extensions = ['.mp4', '.mov', '.avi', '.mkv', '.wmv', '.flv', '.webm']
    video_files = []
    
    for file in os.listdir(video_dir):
        if any(file.lower().endswith(ext) for ext in video_extensions):
            video_files.append(os.path.join(video_dir, file))
    
    logger.info(f"Found {len(video_files)} video file(s) in {video_dir}")
    return sorted(video_files)

def clear_input_videos():
    """Clear the input_videos directory before processing a new video"""
    try:
        if os.path.exists(INPUT_VIDEOS_DIR):
            for file in os.listdir(INPUT_VIDEOS_DIR):
                file_path = os.path.join(INPUT_VIDEOS_DIR, file)
                try:
                    if os.path.isfile(file_path):
                        os.remove(file_path)
                    elif os.path.isdir(file_path):
                        shutil.rmtree(file_path)
                except Exception as e:
                    logger.warning(f"Could not remove {file_path}: {str(e)}")
        logger.info("Cleared input_videos directory")
    except Exception as e:
        logger.warning(f"Error clearing input_videos: {str(e)}")

def copy_video_to_input(video_path):
    """
    Copy video to input_videos directory for processing
    
    Args:
        video_path (str): Path to source video file
    """
    try:
        clear_input_videos()
        filename = os.path.basename(video_path)
        dest_path = os.path.join(INPUT_VIDEOS_DIR, filename)
        shutil.copy2(video_path, dest_path)
        logger.info(f"Copied {filename} to input_videos directory")
        return dest_path
    except Exception as e:
        logger.error(f"Error copying video: {str(e)}")
        raise

def run_pipeline_with_benchmark(video_path, benchmark_logger):
    """
    Run the video processing pipeline with benchmark logging
    
    Args:
        video_path (str): Path to video file
        benchmark_logger (BenchmarkLogger): Benchmark logger instance
    """
    try:
        # Import main function
        from main import main
        
        # Copy video to input_videos
        copy_video_to_input(video_path)
        
        # Define progress callback that uses benchmark logger
        def progress_callback(stage, stage_name, message):
            # Map stage numbers to stage names for logging
            stage_mapping = {
                1: "Model Loading",
                2: "Audio Extraction",
                3: "Text Extraction (Whisper)",
                4: "Text Summarization (BART)",
                5: "Frame Extraction (Skipped)",
                6: "Audio Timestamp Summary",
                7: "Audio Summary",
                8: "Video Summary"
            }
            
            mapped_name = stage_mapping.get(stage, stage_name)
            
            # For the final "Processing Complete" update (stage 8 with that name),
            # we only want to close the current stage and NOT start a new one.
            # Otherwise the tiny gap between that call and pipeline end
            # overwrites the real "Video Summary" timing with ~0 seconds.
            if stage_name == "Processing Complete":
                if benchmark_logger.current_stage:
                    benchmark_logger.end_stage()
                return
            
            # For normal stage transitions:
            # End previous stage if it exists, then start the new one.
            if benchmark_logger.current_stage:
                benchmark_logger.end_stage()
            
            if stage > 0:  # Don't log stage 0 (Initializing)
                benchmark_logger.start_stage(mapped_name)
        
        # Run main pipeline
        logger.info("Starting video processing pipeline...")
        result = main(
            summary_length=0.5,
            include_timestamps=True,
            progress_callback=progress_callback
        )
        
        # End final stage
        if benchmark_logger.current_stage:
            benchmark_logger.end_stage()
        
        logger.info("Pipeline completed successfully")
        return result
        
    except Exception as e:
        logger.error(f"Error running pipeline: {str(e)}")
        # End current stage if active
        if benchmark_logger.current_stage:
            benchmark_logger.end_stage()
        raise

def process_single_video(video_path):
    """
    Process a single video and return benchmark data
    
    Args:
        video_path (str): Path to video file
        
    Returns:
        dict: Benchmark data for the video
    """
    video_name = Path(video_path).stem
    logger.info(f"\n{'='*60}")
    logger.info(f"Processing video: {video_name}")
    logger.info(f"Video path: {video_path}")
    logger.info(f"{'='*60}")
    
    # Get video duration
    logger.info("Getting video duration...")
    video_duration = get_video_duration(video_path)
    
    if video_duration == 0:
        logger.warning(f"Could not determine video duration for {video_name}. Skipping.")
        return None
    
    logger.info(f"Video duration: {video_duration:.2f} seconds ({video_duration/60:.2f} minutes)")
    
    # Initialize benchmark logger
    benchmark_logger = BenchmarkLogger(
        video_name=video_name,
        video_duration=video_duration
    )
    
    try:
        # Run pipeline with benchmark logging
        with benchmark_logger.stage("Total Processing"):
            run_pipeline_with_benchmark(video_path, benchmark_logger)
        
        # Save benchmark data
        benchmark_data = benchmark_logger.save()
        
        # Print summary
        logger.info("\n" + benchmark_logger.get_summary())
        
        return benchmark_data
        
    except Exception as e:
        logger.error(f"Error processing video {video_name}: {str(e)}")
        # Still save partial benchmark data
        try:
            benchmark_data = benchmark_logger.save()
            return benchmark_data
        except:
            return None
    finally:
        # Cleanup
        clear_input_videos()
        # Clear output_files if exists (to avoid confusion)
        output_files_dir = os.path.join(BASE_DIR, "output_files")
        if os.path.exists(output_files_dir):
            try:
                shutil.rmtree(output_files_dir)
                logger.info("Cleaned up output_files directory")
            except Exception as e:
                logger.warning(f"Could not clean up output_files: {str(e)}")

def load_existing_results():
    """Load existing benchmark results"""
    if os.path.exists(RESULTS_FILE):
        try:
            with open(RESULTS_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            logger.warning(f"Could not load existing results: {str(e)}")
    return {}

def save_results(all_results):
    """Save all benchmark results to JSON file"""
    try:
        with open(RESULTS_FILE, 'w', encoding='utf-8') as f:
            json.dump(all_results, f, indent=2, ensure_ascii=False)
        logger.info(f"Results saved to: {RESULTS_FILE}")
    except Exception as e:
        logger.error(f"Error saving results: {str(e)}")
        raise

def generate_report(all_results):
    """Generate a markdown report from benchmark results"""
    report_file = os.path.join(BENCHMARKS_DIR, "baseline_report.md")
    
    try:
        with open(report_file, 'w', encoding='utf-8') as f:
            f.write("# Baseline Benchmark Report\n\n")
            f.write(f"Generated: {Path(__file__).stat().st_mtime}\n\n")
            f.write("## Summary\n\n")
            
            if not all_results:
                f.write("No benchmark results available.\n")
                return
            
            # Calculate averages
            total_videos = len(all_results)
            avg_duration = sum(r.get('video_duration_seconds', 0) for r in all_results.values()) / total_videos
            avg_processing = sum(r.get('total_processing_time_seconds', 0) for r in all_results.values()) / total_videos
            avg_ratio = sum(r.get('processing_ratio', 0) for r in all_results.values()) / total_videos
            
            f.write(f"- Total Videos Processed: {total_videos}\n")
            f.write(f"- Average Video Duration: {avg_duration/60:.2f} minutes\n")
            f.write(f"- Average Processing Time: {avg_processing/60:.2f} minutes\n")
            f.write(f"- Average Processing Ratio: {avg_ratio:.2f}x\n\n")
            
            f.write("## Detailed Results\n\n")
            f.write("| Video Name | Duration (min) | Processing Time (min) | Ratio |\n")
            f.write("|------------|----------------|------------------------|-------|\n")
            
            for video_name, data in sorted(all_results.items(), 
                                          key=lambda x: x[1].get('video_duration_seconds', 0)):
                duration_min = data.get('video_duration_minutes', 0)
                processing_min = data.get('total_processing_time_minutes', 0)
                ratio = data.get('processing_ratio', 0)
                f.write(f"| {video_name} | {duration_min:.2f} | {processing_min:.2f} | {ratio:.2f}x |\n")
            
            f.write("\n## Stage Timings\n\n")
            f.write("| Video | Stage | Time (min) | % of Total |\n")
            f.write("|-------|-------|------------|------------|\n")
            
            for video_name, data in sorted(all_results.items()):
                stage_timings = data.get('stage_timings_minutes', {})
                total_time = data.get('total_processing_time_minutes', 0)
                
                for stage, timing in stage_timings.items():
                    percentage = (timing / total_time * 100) if total_time > 0 else 0
                    f.write(f"| {video_name} | {stage} | {timing:.2f} | {percentage:.1f}% |\n")
        
        logger.info(f"Report generated: {report_file}")
        
    except Exception as e:
        logger.error(f"Error generating report: {str(e)}")

def main():
    """Main function to run benchmarks on all videos"""
    logger.info("=== Video Processing Benchmark Pipeline ===")
    logger.info(f"Video benchmark directory: {VIDEO_BENCHMARK_DIR}")
    logger.info(f"Results will be saved to: {RESULTS_FILE}")
    
    # Get all video files
    video_files = get_video_files(VIDEO_BENCHMARK_DIR)
    
    if not video_files:
        logger.error("No video files found. Please run download_video_benchmark.py first.")
        return
    
    # Load existing results
    all_results = load_existing_results()
    
    # Process each video
    for i, video_path in enumerate(video_files, 1):
        try:
            logger.info(f"\n\n{'#'*60}")
            logger.info(f"Processing video {i}/{len(video_files)}")
            logger.info(f"{'#'*60}\n")
            
            video_name = Path(video_path).stem
            
            # Skip if already processed
            if video_name in all_results:
                logger.info(f"Skipping {video_name} - already processed")
                continue
            
            # Process video
            benchmark_data = process_single_video(video_path)
            
            if benchmark_data:
                all_results[video_name] = benchmark_data
                save_results(all_results)
            else:
                logger.warning(f"Failed to get benchmark data for {video_name}")
            
        except Exception as e:
            logger.error(f"Error processing video {video_path}: {str(e)}")
            continue
    
    # Generate final report
    logger.info("\n" + "="*60)
    logger.info("Generating benchmark report...")
    generate_report(all_results)
    
    logger.info("\n" + "="*60)
    logger.info("Benchmark pipeline completed!")
    logger.info(f"Results saved to: {RESULTS_FILE}")
    logger.info(f"Report generated in: {BENCHMARKS_DIR}")

if __name__ == "__main__":
    main()


