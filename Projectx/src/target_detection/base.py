# src/target_detection/base.py
from dataclasses import dataclass
from typing import Optional, Tuple, Dict, Any
import numpy as np


@dataclass
class TargetInfo:
    found: bool
    bbox: Optional[Tuple[int, int, int, int]] = None  # x, y, w, h in screen coords
    hp_percent: Optional[float] = None  # 0.0 - 100.0 or None
    name: Optional[str] = None
    is_player: Optional[bool] = None
    method: Optional[str] = None  # which detector produced this
    meta: Optional[Dict[str, Any]] = (
        None  # optional extra info (raw OCR text, confidences...)
    )


class BaseDetector:
    """
    Abstract detector interface. All detectors must implement detect(frame, search_region=None).
    - frame: full-screen BGR numpy array (as OpenCV uses)
    - search_region: optional (x,y,w,h) to restrict search; if None use full frame
    Returns TargetInfo
    """

    name = "base"

    def __init__(self, config):
        self.config = config

    def detect(self, frame: np.ndarray, search_region=None) -> TargetInfo:
        raise NotImplementedError("Detect must be implemented by subclasses")
