# src/target_detection/integration.py
from ..config import Config
from . import build_registry
import threading


# Singleton-ish helper to initialize and reuse detector across GUI threads
class TargetSystem:
    def __init__(self, config_path="config/target_detection.json"):
        self.config = Config(config_path)
        self.registry = build_registry(self.config)
        # detector instance currently active (recreated on config change)
        self._detector = self.registry.create_active()
        self._lock = threading.Lock()

    def reload(self):
        # reload config (if changed by UI) and recreate detector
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
        # thread-safe detect wrapper
        with self._lock:
            return self._detector.detect(frame, search_region=search_region)


# convenience global (import TargetSystemSingleton in GUI)
TargetSystemSingleton = TargetSystem()
