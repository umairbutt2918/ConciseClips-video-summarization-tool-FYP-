import logging
import os
from pathlib import Path
from typing import List, Tuple, Dict

import cv2
import numpy as np
import torch
from sklearn.cluster import KMeans
from torchvision import models, transforms


logging.basicConfig(level=logging.INFO, format="%(message)s")
logger = logging.getLogger(__name__)


class CNNKeyframeExtractor:
    """
    Extract visual keyframes from videos using EfficientNet-B0 features + KMeans clustering.

    This module is designed to be optional and controlled by a config flag.
    It does NOT change the existing audio/video summary logic; it produces
    auxiliary keyframe data that can be used later (e.g., for frontend display).
    """

    def __init__(
        self,
        device: str = "cuda" if torch.cuda.is_available() else "cpu",
        frame_interval: float = 1.0,
        max_frames: int = 500,
        n_keyframes: int = 20,
        output_dir: str = "output_files/keyframes",
    ):
        """
        Args:
            device: 'cuda' or 'cpu' (auto-selected by default).
            frame_interval: seconds between sampled frames.
            max_frames: max frames to sample per video (cap for long videos).
            n_keyframes: target number of keyframes to select.
            output_dir: base directory to save extracted keyframe images.
        """
        self.device = torch.device(device if torch.cuda.is_available() or device == "cpu" else "cpu")
        self.frame_interval = frame_interval
        self.max_frames = max_frames
        self.n_keyframes = n_keyframes
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

        self.model = None
        self.preprocess = transforms.Compose(
            [
                transforms.ToPILImage(),
                transforms.Resize((224, 224)),
                transforms.ToTensor(),
                transforms.Normalize(
                    mean=[0.485, 0.456, 0.406],
                    std=[0.229, 0.224, 0.225],
                ),
            ]
        )

    def _load_model(self):
        if self.model is not None:
            return

        logger.info(f"Loading EfficientNet-B0 backbone on {self.device} for keyframe extraction...")
        # We use pretrained ImageNet weights; they will be downloaded by PyTorch if not cached yet.
        effnet = models.efficientnet_b0(weights=models.EfficientNet_B0_Weights.IMAGENET1K_V1)
        # Remove classifier, keep feature extractor + global pooling
        effnet.classifier = torch.nn.Identity()
        effnet.eval()
        effnet.to(self.device)
        self.model = effnet
        logger.info("EfficientNet-B0 loaded for keyframe extraction")

    def _sample_frames(self, video_path: str) -> Tuple[List[np.ndarray], List[float]]:
        """
        Sample frames from a video at fixed time intervals.
        Returns:
            frames: list of BGR images (numpy arrays)
            timestamps: list of timestamps in seconds corresponding to each frame
        """
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            logger.warning(f"Could not open video for CNN keyframes: {video_path}")
            return [], []

        fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
        duration = total_frames / fps if fps > 0 else 0

        logger.info(
            f"Sampling frames for CNN keyframes: {os.path.basename(video_path)} "
            f"(duration ~ {duration:.1f}s, fps={fps:.1f}, total_frames={total_frames})"
        )

        frames: List[np.ndarray] = []
        timestamps: List[float] = []

        if duration <= 0:
            cap.release()
            return frames, timestamps

        current_time = 0.0
        while current_time < duration and len(frames) < self.max_frames:
            frame_idx = int(current_time * fps)
            cap.set(cv2.CAP_PROP_POS_FRAMES, frame_idx)
            success, frame = cap.read()
            if not success:
                break
            frames.append(frame)
            timestamps.append(current_time)
            current_time += self.frame_interval

        cap.release()
        logger.info(f"Sampled {len(frames)} frames for CNN keyframe analysis")
        return frames, timestamps

    def _extract_features(self, frames: List[np.ndarray]) -> np.ndarray:
        """
        Compute EfficientNet-B0 features for sampled frames.
        Returns:
            features: numpy array of shape (N, D)
        """
        if not frames:
            return np.empty((0, 0))

        self._load_model()

        batch_tensors: List[torch.Tensor] = []
        for frame in frames:
            # Convert BGR (OpenCV) to RGB
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            tensor = self.preprocess(rgb)
            batch_tensors.append(tensor)

        batch = torch.stack(batch_tensors).to(self.device)

        with torch.no_grad():
            feats = self.model(batch)  # (N, D)

        features = feats.cpu().numpy()
        return features

    def _select_keyframes(self, features: np.ndarray, timestamps: List[float]) -> List[int]:
        """
        Select representative frame indices using KMeans clustering on features.
        """
        if features.size == 0 or len(timestamps) == 0:
            return []

        n_frames = features.shape[0]
        k = min(self.n_keyframes, n_frames)
        if k <= 0:
            return []

        logger.info(f"Clustering {n_frames} frames into {k} clusters for keyframe selection...")
        kmeans = KMeans(n_clusters=k, n_init=5, random_state=42)
        kmeans.fit(features)
        centers = kmeans.cluster_centers_

        # For each cluster, pick frame closest to centroid
        keyframe_indices: List[int] = []
        for cluster_idx in range(k):
            cluster_mask = kmeans.labels_ == cluster_idx
            cluster_feats = features[cluster_mask]
            if cluster_feats.size == 0:
                continue
            cluster_indices = np.where(cluster_mask)[0]
            dists = np.linalg.norm(cluster_feats - centers[cluster_idx], axis=1)
            best_local_idx = int(cluster_indices[np.argmin(dists)])
            keyframe_indices.append(best_local_idx)

        # Sort by time
        keyframe_indices = sorted(set(keyframe_indices), key=lambda i: timestamps[i])
        logger.info(f"Selected {len(keyframe_indices)} keyframes")
        return keyframe_indices

    def process_video(self, video_path: str) -> Dict:
        """
        End-to-end processing for a single video:
          - Sample frames
          - Extract CNN features
          - Cluster and choose keyframes
          - Save keyframe images

        Returns:
            dict with metadata:
            {
              "video_path": str,
              "keyframes": [
                 {"index": int, "timestamp": float, "image_path": str},
                 ...
              ]
            }
        """
        frames, timestamps = self._sample_frames(video_path)
        if not frames:
            return {"video_path": video_path, "keyframes": []}

        features = self._extract_features(frames)
        key_indices = self._select_keyframes(features, timestamps)

        video_name = Path(video_path).stem
        video_out_dir = self.output_dir / video_name
        video_out_dir.mkdir(parents=True, exist_ok=True)

        keyframes_meta = []
        for idx in key_indices:
            ts = timestamps[idx]
            frame = frames[idx]
            # Save as image
            ts_str = f"{int(ts//60):02d}_{int(ts%60):02d}"
            img_name = f"keyframe_{idx:04d}_{ts_str}.jpg"
            img_path = video_out_dir / img_name
            cv2.imwrite(str(img_path), frame)
            keyframes_meta.append(
                {"index": int(idx), "timestamp": float(ts), "image_path": str(img_path)}
            )

        logger.info(
            f"Saved {len(keyframes_meta)} keyframe images for {os.path.basename(video_path)} "
            f"to {video_out_dir}"
        )

        return {"video_path": video_path, "keyframes": keyframes_meta}


def extract_keyframes_for_all_videos(
    video_dir: str = "input_videos",
    device: str = "cuda" if torch.cuda.is_available() else "cpu",
) -> Dict[str, Dict]:
    """
    Convenience helper to process all videos in a directory.
    Returns mapping from video filename to keyframe metadata dict.
    """
    extractor = CNNKeyframeExtractor(device=device)

    results: Dict[str, Dict] = {}
    if not os.path.exists(video_dir):
        logger.warning(f"Video directory not found for CNN keyframes: {video_dir}")
        return results

    for fname in os.listdir(video_dir):
        if not fname.lower().endswith((".mp4", ".mov", ".avi", ".mkv", ".wmv", ".flv", ".webm")):
            continue
        video_path = os.path.join(video_dir, fname)
        logger.info(f"Running CNN keyframe extraction for: {fname}")
        meta = extractor.process_video(video_path)
        results[fname] = meta

    return results





