# src/target_detection/registry.py
from typing import Dict, Type, Optional
from .base import BaseDetector
from ..config import Config


class DetectorRegistry:
    def __init__(self, config: Optional[Config] = None):
        self._registry: Dict[str, Type[BaseDetector]] = {}
        self.config = config or Config()

    def register(self, detector_cls: Type[BaseDetector]):
        self._registry[detector_cls.name] = detector_cls

    def list_detectors(self):
        return list(self._registry.keys())

    def get(self, name: str):
        return self._registry.get(name)

    def create(self, name: str):
        cls = self.get(name)
        if not cls:
            raise KeyError(f"Detector {name} not registered")
        cfg = self.config.get_detector_config(name)
        return cls(cfg)

    def create_active(self):
        active = self.config.get("active_detector") or "yolo"
        cls = self.get(active)
        if not cls:
            cls = self.get("yolo") or next(iter(self._registry.values()))
        cfg = self.config.get_detector_config(active)
        return cls(cfg)
