# src/target_detection/integration.py
from ..config import Config
from . import build_registry
import threading


class TargetSystem:
    def __init__(self, config_path="config/target_detection.json"):
        self.config = Config(config_path)
        self.registry = build_registry(self.config)
        self._detector = self.registry.create_active()
        self._lock = threading.Lock()

    def reload(self):
        with self._lock:
            self.config.load()
            self.registry = build_registry(self.config)
            self._detector = self.registry.create_active()

    def set_active_detector(self, name: str):
        self.config.set_active_detector(name)
        self.reload()

    def get_active_detector_name(self):
        return self.config.get("active_detector")

    def detect(self, frame, search_region=None):
        with self._lock:
            return self._detector.detect(frame, search_region=search_region)


TargetSystemSingleton = TargetSystem()
