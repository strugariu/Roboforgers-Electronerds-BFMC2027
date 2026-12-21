from __future__ import annotations

import copy
import json
import math
from collections import Counter, deque
from pathlib import Path
from typing import Any

import cv2
import numpy as np

DEFAULT_HSV_CONFIG: dict[str, Any] = {
    "red": {
        "low_range": [[0, 100, 100], [10, 255, 255]],
        "high_range": [[170, 100, 100], [179, 255, 255]],
    },
    "yellow": {
        "range": [[18, 100, 100], [35, 255, 255]],
    },
    "green": {
        "range": [[40, 80, 100], [85, 255, 255]],
    },
    "min_pixels": 20,        
    "min_ratio": 0.02,       
    "min_margin": 1.5,       
    "inner_padding": 0.10,   
    "morph_kernel": 3,       
    "small_roi_pixels": 600, 
}


COLOR_BGR: dict[str, tuple[int, int, int]] = {
    "red": (0, 0, 255),
    "yellow": (0, 255, 255),
    "green": (0, 255, 0),
    "unknown": (180, 180, 180),
}


def load_hsv_config(config_path: str | Path | None = None) -> dict[str, Any]:
    """Load HSV thresholds from JSON if present, falling back to DEFAULT_HSV_CONFIG."""
    cfg = copy.deepcopy(DEFAULT_HSV_CONFIG)
    if config_path is None:
        return cfg

    path = Path(config_path)
    if not path.exists():
        return cfg

    try:
        with path.open("r", encoding="utf-8") as f:
            loaded = json.load(f)
    except (OSError, json.JSONDecodeError) as exc:
        print(f"Warning: could not read HSV config {path} ({exc}); using defaults.")
        return cfg

    for key, value in loaded.items():
        if isinstance(value, dict) and isinstance(cfg.get(key), dict):
            cfg[key].update(value)
        else:
            cfg[key] = value
    return cfg


def save_hsv_config(cfg: dict[str, Any], config_path: str | Path) -> Path:
    """Save HSV thresholds dictionary to JSON."""
    path = Path(config_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2)
    return path


def _clean_mask(mask: np.ndarray, kernel_size: int) -> np.ndarray:
    if kernel_size and kernel_size > 1:
        k = int(kernel_size)
        if k % 2 == 0:
            k += 1
        kernel = np.ones((k, k), dtype=np.uint8)
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
    return mask


def build_color_masks(
    hsv_img: np.ndarray,
    cfg: dict[str, Any],
    morph_kernel: int | None = None,
) -> dict[str, np.ndarray]:
    """Create binary masks for red, yellow, and green from an HSV image.

    `morph_kernel` overrides cfg["morph_kernel"] (use 1 to disable the opening).
    """
    red_cfg = cfg["red"]
    red_low = cv2.inRange(
        hsv_img,
        np.array(red_cfg["low_range"][0], dtype=np.uint8),
        np.array(red_cfg["low_range"][1], dtype=np.uint8),
    )
    red_high = cv2.inRange(
        hsv_img,
        np.array(red_cfg["high_range"][0], dtype=np.uint8),
        np.array(red_cfg["high_range"][1], dtype=np.uint8),
    )
    red_mask = cv2.bitwise_or(red_low, red_high)

    yellow_cfg = cfg["yellow"]
    yellow_mask = cv2.inRange(
        hsv_img,
        np.array(yellow_cfg["range"][0], dtype=np.uint8),
        np.array(yellow_cfg["range"][1], dtype=np.uint8),
    )

    green_cfg = cfg["green"]
    green_mask = cv2.inRange(
        hsv_img,
        np.array(green_cfg["range"][0], dtype=np.uint8),
        np.array(green_cfg["range"][1], dtype=np.uint8),
    )

    k_size = int(cfg.get("morph_kernel", 3)) if morph_kernel is None else int(morph_kernel)
    return {
        "red": _clean_mask(red_mask, k_size),
        "yellow": _clean_mask(yellow_mask, k_size),
        "green": _clean_mask(green_mask, k_size),
    }


def _unknown_result() -> dict[str, Any]:
    return {
        "color": "unknown",
        "counts": {"red": 0, "yellow": 0, "green": 0},
        "ratio": 0.0,
        "roi_size": (0, 0),
    }


def classify_traffic_light(
    frame_bgr: np.ndarray,
    x1: float,
    y1: float,
    x2: float,
    y2: float,
    cfg: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Crop a detected traffic-light box and classify its active color via HSV masks."""
    if cfg is None:
        cfg = DEFAULT_HSV_CONFIG
    if frame_bgr is None or frame_bgr.size == 0:
        return _unknown_result()

    frame_h, frame_w = frame_bgr.shape[:2]
    ix1 = max(0, min(frame_w - 1, int(round(x1))))
    iy1 = max(0, min(frame_h - 1, int(round(y1))))
    ix2 = max(0, min(frame_w, int(round(x2))))
    iy2 = max(0, min(frame_h, int(round(y2))))

    if ix2 <= ix1 or iy2 <= iy1:
        return _unknown_result()

    
    padding = float(cfg.get("inner_padding", 0.10))
    box_w = ix2 - ix1
    box_h = iy2 - iy1
    pad_x = int(box_w * padding)
    pad_y = int(box_h * padding)
    if (ix2 - pad_x) - (ix1 + pad_x) >= 3 and (iy2 - pad_y) - (iy1 + pad_y) >= 3:
        ix1 += pad_x
        ix2 -= pad_x
        iy1 += pad_y
        iy2 -= pad_y

    roi = frame_bgr[iy1:iy2, ix1:ix2]
    total_pixels = int(roi.shape[0] * roi.shape[1])
    if total_pixels == 0:
        return _unknown_result()

    
    small_roi = total_pixels < int(cfg.get("small_roi_pixels", 600))
    kernel = 1 if small_roi else int(cfg.get("morph_kernel", 3))

    hsv_roi = cv2.cvtColor(roi, cv2.COLOR_BGR2HSV)
    masks = build_color_masks(hsv_roi, cfg, morph_kernel=kernel)
    counts = {color: int(cv2.countNonZero(mask)) for color, mask in masks.items()}

    ordered = sorted(counts.items(), key=lambda kv: kv[1], reverse=True)
    best_color, best_count = ordered[0]
    second_count = ordered[1][1]
    best_ratio = best_count / float(total_pixels)

    min_ratio = float(cfg.get("min_ratio", 0.02))
    min_margin = float(cfg.get("min_margin", 1.5))
    
    eff_min_pixels = max(3, min(int(cfg.get("min_pixels", 20)), int(total_pixels * min_ratio)))

    confident = (
        best_count >= eff_min_pixels
        and best_ratio >= min_ratio
        and best_count >= min_margin * max(second_count, 1)
    )
    detected_color = best_color if confident else "unknown"

    return {
        "color": detected_color,
        "counts": counts,
        "ratio": best_ratio,
        "roi_size": (int(roi.shape[1]), int(roi.shape[0])),
    }


class TrafficLightSmoother:
    """Majority vote over the last N frames per light (centroid-matched).

    Single-frame HSV results flicker; call begin_frame() once per frame, then update()
    for each detected traffic light and use the returned color.
    """

    def __init__(self, history: int = 5, max_dist: float = 60.0, max_age: int = 10) -> None:
        self.history = max(1, int(history))
        self.max_dist = float(max_dist)
        self.max_age = int(max_age)
        self._tracks: list[dict[str, Any]] = []
        self._frame = 0

    def begin_frame(self) -> None:
        self._frame += 1
        self._tracks = [t for t in self._tracks if self._frame - t["frame"] <= self.max_age]

    def update(self, cx: float, cy: float, color: str) -> str:
        best: dict[str, Any] | None = None
        best_dist = self.max_dist
        for track in self._tracks:
            if track["frame"] == self._frame:  
                continue
            dist = math.hypot(track["cx"] - cx, track["cy"] - cy)
            if dist < best_dist:
                best, best_dist = track, dist

        if best is None:
            best = {"hist": deque(maxlen=self.history)}
            self._tracks.append(best)
        best.update(cx=cx, cy=cy, frame=self._frame)
        best["hist"].append(color)

        votes = Counter(c for c in best["hist"] if c != "unknown")
        if not votes:
            return "unknown"
        return votes.most_common(1)[0][0]
