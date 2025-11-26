# src/target_detection/__init__.py
from .base import BaseDetector, TargetInfo
from .yolo_detector import YoloDetector
from .scryde_detector import ScrydeDetector
from .pixel_ratio_detector import PixelRatioDetector
from .registry import DetectorRegistry


# helper to build registry with defaults
def build_registry(config=None):
    reg = DetectorRegistry(config)
    reg.register(YoloDetector)
    reg.register(ScrydeDetector)
    reg.register(PixelRatioDetector)
    return reg
