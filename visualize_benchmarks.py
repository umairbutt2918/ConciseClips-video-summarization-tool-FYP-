import os
import json
import matplotlib.pyplot as plt
import numpy as np
from pathlib import Path
import logging

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Directories
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
BENCHMARKS_DIR = os.path.join(BASE_DIR, "benchmarks")
RESULTS_FILE = os.path.join(BENCHMARKS_DIR, "baseline_results.json")
OUTPUT_DIR = os.path.join(BENCHMARKS_DIR, "graphs")
os.makedirs(OUTPUT_DIR, exist_ok=True)

def load_benchmark_data(results_file=RESULTS_FILE):
    """Load benchmark results from JSON file"""
    if not os.path.exists(results_file):
        logger.error(f"Results file not found: {results_file}")
        return None
    
    try:
        with open(results_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        logger.info(f"Loaded benchmark data for {len(data)} videos")
        return data
    except Exception as e:
        logger.error(f"Error loading benchmark data: {str(e)}")
        return None

def create_video_duration_vs_processing_time_graph(data):
    """Create graph showing video duration vs total processing time"""
    video_names = []
    durations = []
    processing_times = []
    
    # Sort by video duration
    sorted_data = sorted(data.items(), key=lambda x: x[1].get('video_duration_seconds', 0))
    
    for video_name, video_data in sorted_data:
        video_names.append(video_name)
        durations.append(video_data.get('video_duration_minutes', 0))
        processing_times.append(video_data.get('total_processing_time_minutes', 0))
    
    plt.figure(figsize=(12, 8))
    
    # Create bar chart
    x = np.arange(len(video_names))
    width = 0.35
    
    bars1 = plt.bar(x - width/2, durations, width, label='Video Duration (min)', color='#3498db', alpha=0.8)
    bars2 = plt.bar(x + width/2, processing_times, width, label='Processing Time (min)', color='#e74c3c', alpha=0.8)
    
    plt.xlabel('Videos (sorted by duration)', fontsize=12, fontweight='bold')
    plt.ylabel('Time (minutes)', fontsize=12, fontweight='bold')
    plt.title('Video Duration vs Total Processing Time', fontsize=14, fontweight='bold')
    plt.xticks(x, [name[:30] + '...' if len(name) > 30 else name for name in video_names], 
               rotation=45, ha='right', fontsize=9)
    plt.legend(fontsize=11)
    plt.grid(axis='y', alpha=0.3, linestyle='--')
    plt.tight_layout()
    
    # Add value labels on bars
    for bars in [bars1, bars2]:
        for bar in bars:
            height = bar.get_height()
            plt.text(bar.get_x() + bar.get_width()/2., height,
                    f'{height:.1f}',
                    ha='center', va='bottom', fontsize=8)
    
    output_path = os.path.join(OUTPUT_DIR, "video_duration_vs_processing_time.png")
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    logger.info(f"Saved graph: {output_path}")
    plt.close()

def create_processing_ratio_graph(data):
    """Create graph showing processing ratio for each video"""
    video_names = []
    ratios = []
    
    # Sort by video duration
    sorted_data = sorted(data.items(), key=lambda x: x[1].get('video_duration_seconds', 0))
    
    for video_name, video_data in sorted_data:
        video_names.append(video_name)
        ratios.append(video_data.get('processing_ratio', 0))
    
    plt.figure(figsize=(12, 6))
    
    colors = ['#e74c3c' if r > 1.0 else '#2ecc71' for r in ratios]  # Red if > 1.0, green if <= 1.0
    
    bars = plt.bar(range(len(video_names)), ratios, color=colors, alpha=0.8, edgecolor='black', linewidth=1)
    
    # Add horizontal line at ratio = 1.0
    plt.axhline(y=1.0, color='#f39c12', linestyle='--', linewidth=2, label='Real-time (1.0x)', zorder=0)
    
    plt.xlabel('Videos (sorted by duration)', fontsize=12, fontweight='bold')
    plt.ylabel('Processing Ratio', fontsize=12, fontweight='bold')
    plt.title('Processing Ratio (Processing Time / Video Duration)', fontsize=14, fontweight='bold')
    plt.xticks(range(len(video_names)), 
               [name[:30] + '...' if len(name) > 30 else name for name in video_names], 
               rotation=45, ha='right', fontsize=9)
    plt.legend(fontsize=11)
    plt.grid(axis='y', alpha=0.3, linestyle='--')
    plt.tight_layout()
    
    # Add value labels on bars
    for i, (bar, ratio) in enumerate(zip(bars, ratios)):
        height = bar.get_height()
        plt.text(bar.get_x() + bar.get_width()/2., height,
                f'{ratio:.2f}x',
                ha='center', va='bottom' if height > 0.1 else 'top', fontsize=9, fontweight='bold')
    
    output_path = os.path.join(OUTPUT_DIR, "processing_ratio.png")
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    logger.info(f"Saved graph: {output_path}")
    plt.close()

def create_stage_timings_stacked_graph(data):
    """Create stacked bar chart showing breakdown of each stage timing"""
    video_names = []
    stage_data = {}
    
    # Collect all unique stage names
    all_stages = set()
    for video_data in data.values():
        stage_timings = video_data.get('stage_timings_minutes', {})
        all_stages.update(stage_timings.keys())
    
    all_stages = sorted(all_stages)
    
    # Sort by video duration
    sorted_data = sorted(data.items(), key=lambda x: x[1].get('video_duration_seconds', 0))
    
    for video_name, video_data in sorted_data:
        video_names.append(video_name)
        stage_timings = video_data.get('stage_timings_minutes', {})
        for stage in all_stages:
            if stage not in stage_data:
                stage_data[stage] = []
            stage_data[stage].append(stage_timings.get(stage, 0))
    
    plt.figure(figsize=(14, 8))
    
    # Create stacked bar chart
    x = np.arange(len(video_names))
    bottom = np.zeros(len(video_names))
    
    # Color palette for stages
    colors = plt.cm.Set3(np.linspace(0, 1, len(all_stages)))
    
    for i, stage in enumerate(all_stages):
        values = stage_data[stage]
        plt.bar(x, values, bottom=bottom, label=stage, color=colors[i], alpha=0.8, edgecolor='white', linewidth=0.5)
        bottom += values
    
    plt.xlabel('Videos (sorted by duration)', fontsize=12, fontweight='bold')
    plt.ylabel('Time (minutes)', fontsize=12, fontweight='bold')
    plt.title('Stage-wise Processing Time Breakdown', fontsize=14, fontweight='bold')
    plt.xticks(x, [name[:25] + '...' if len(name) > 25 else name for name in video_names], 
               rotation=45, ha='right', fontsize=8)
    plt.legend(bbox_to_anchor=(1.05, 1), loc='upper left', fontsize=9)
    plt.grid(axis='y', alpha=0.3, linestyle='--')
    plt.tight_layout()
    
    output_path = os.path.join(OUTPUT_DIR, "stage_timings_stacked.png")
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    logger.info(f"Saved graph: {output_path}")
    plt.close()

def create_stage_timings_heatmap(data):
    """Create heatmap showing stage timings across all videos"""
    video_names = []
    stage_data = {}
    
    # Collect all unique stage names
    all_stages = set()
    for video_data in data.values():
        stage_timings = video_data.get('stage_timings_minutes', {})
        all_stages.update(stage_timings.keys())
    
    all_stages = sorted(all_stages)
    
    # Sort by video duration
    sorted_data = sorted(data.items(), key=lambda x: x[1].get('video_duration_seconds', 0))
    
    matrix = []
    for video_name, video_data in sorted_data:
        video_names.append(video_name)
        stage_timings = video_data.get('stage_timings_minutes', {})
        row = [stage_timings.get(stage, 0) for stage in all_stages]
        matrix.append(row)
    
    matrix = np.array(matrix)
    
    plt.figure(figsize=(14, max(8, len(video_names) * 0.5)))
    
    im = plt.imshow(matrix, aspect='auto', cmap='YlOrRd', interpolation='nearest')
    
    # Set ticks
    plt.xticks(range(len(all_stages)), all_stages, rotation=45, ha='right', fontsize=9)
    plt.yticks(range(len(video_names)), 
               [name[:40] + '...' if len(name) > 40 else name for name in video_names], 
               fontsize=8)
    
    # Add colorbar
    cbar = plt.colorbar(im, fraction=0.046, pad=0.04)
    cbar.set_label('Time (minutes)', fontsize=11, fontweight='bold')
    
    # Add text annotations
    for i in range(len(video_names)):
        for j in range(len(all_stages)):
            value = matrix[i, j]
            if value > 0:
                text_color = 'white' if value > matrix.max() * 0.5 else 'black'
                plt.text(j, i, f'{value:.1f}', ha='center', va='center', 
                        color=text_color, fontsize=7, fontweight='bold')
    
    plt.xlabel('Processing Stages', fontsize=12, fontweight='bold')
    plt.ylabel('Videos (sorted by duration)', fontsize=12, fontweight='bold')
    plt.title('Stage-wise Processing Time Heatmap', fontsize=14, fontweight='bold')
    plt.tight_layout()
    
    output_path = os.path.join(OUTPUT_DIR, "stage_timings_heatmap.png")
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    plt.close()
    logger.info(f"Saved graph: {output_path}")

def create_scatter_plot_duration_vs_ratio(data):
    """Create scatter plot showing video duration vs processing ratio"""
    durations = []
    ratios = []
    video_names = []
    
    for video_name, video_data in data.items():
        durations.append(video_data.get('video_duration_minutes', 0))
        ratios.append(video_data.get('processing_ratio', 0))
        video_names.append(video_name)
    
    plt.figure(figsize=(10, 6))
    
    scatter = plt.scatter(durations, ratios, s=100, alpha=0.6, c=durations, 
                         cmap='viridis', edgecolors='black', linewidth=1.5)
    
    # Add horizontal line at ratio = 1.0
    plt.axhline(y=1.0, color='#e74c3c', linestyle='--', linewidth=2, label='Real-time (1.0x)', zorder=0)
    
    plt.xlabel('Video Duration (minutes)', fontsize=12, fontweight='bold')
    plt.ylabel('Processing Ratio', fontsize=12, fontweight='bold')
    plt.title('Video Duration vs Processing Ratio', fontsize=14, fontweight='bold')
    plt.legend(fontsize=11)
    plt.grid(alpha=0.3, linestyle='--')
    
    # Add colorbar
    cbar = plt.colorbar(scatter)
    cbar.set_label('Video Duration (minutes)', fontsize=11, fontweight='bold')
    
    plt.tight_layout()
    
    output_path = os.path.join(OUTPUT_DIR, "duration_vs_ratio_scatter.png")
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    logger.info(f"Saved graph: {output_path}")
    plt.close()

def create_average_stage_timings_graph(data):
    """Create graph showing average time for each stage"""
    all_stages = set()
    for video_data in data.values():
        stage_timings = video_data.get('stage_timings_minutes', {})
        all_stages.update(stage_timings.keys())
    
    all_stages = sorted(all_stages)
    
    stage_averages = {}
    for stage in all_stages:
        times = []
        for video_data in data.values():
            stage_timings = video_data.get('stage_timings_minutes', {})
            if stage in stage_timings:
                times.append(stage_timings[stage])
        if times:
            stage_averages[stage] = np.mean(times)
    
    stages = list(stage_averages.keys())
    averages = list(stage_averages.values())
    
    plt.figure(figsize=(12, 6))
    
    bars = plt.bar(range(len(stages)), averages, color='#3498db', alpha=0.8, edgecolor='black', linewidth=1.5)
    
    plt.xlabel('Processing Stages', fontsize=12, fontweight='bold')
    plt.ylabel('Average Time (minutes)', fontsize=12, fontweight='bold')
    plt.title('Average Processing Time per Stage', fontsize=14, fontweight='bold')
    plt.xticks(range(len(stages)), stages, rotation=45, ha='right', fontsize=9)
    plt.grid(axis='y', alpha=0.3, linestyle='--')
    plt.tight_layout()
    
    # Add value labels on bars
    for bar, avg in zip(bars, averages):
        height = bar.get_height()
        plt.text(bar.get_x() + bar.get_width()/2., height,
                f'{avg:.2f}',
                ha='center', va='bottom', fontsize=9, fontweight='bold')
    
    output_path = os.path.join(OUTPUT_DIR, "average_stage_timings.png")
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    logger.info(f"Saved graph: {output_path}")
    plt.close()

def main():
    """Main function to generate all graphs"""
    logger.info("=== Benchmark Visualization Generator ===")
    logger.info(f"Loading data from: {RESULTS_FILE}")
    
    # Load benchmark data
    data = load_benchmark_data()
    
    if not data:
        logger.error("No benchmark data found. Please run benchmark_pipeline.py first.")
        return
    
    if len(data) == 0:
        logger.error("Benchmark data is empty.")
        return
    
    logger.info(f"Generating graphs for {len(data)} videos...")
    
    # Create all graphs
    try:
        create_video_duration_vs_processing_time_graph(data)
        create_processing_ratio_graph(data)
        create_stage_timings_stacked_graph(data)
        create_stage_timings_heatmap(data)
        create_scatter_plot_duration_vs_ratio(data)
        create_average_stage_timings_graph(data)
        
        logger.info(f"\n{'='*60}")
        logger.info("All graphs generated successfully!")
        logger.info(f"Graphs saved to: {OUTPUT_DIR}")
        logger.info(f"{'='*60}\n")
        
        # List generated files
        graph_files = [f for f in os.listdir(OUTPUT_DIR) if f.endswith('.png')]
        logger.info("Generated graphs:")
        for graph_file in sorted(graph_files):
            logger.info(f"  - {graph_file}")
        
    except Exception as e:
        logger.error(f"Error generating graphs: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()






