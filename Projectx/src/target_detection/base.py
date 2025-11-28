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
    method: Optional[str] = None
    meta: Optional[Dict[str, Any]] = None


class BaseDetector:
    name = "base"

    def __init__(self, config):
        self.config = config or {}

    def detect(self, frame: np.ndarray, search_region=None) -> TargetInfo:
        raise NotImplementedError
