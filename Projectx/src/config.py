# src/config.py
import json
from pathlib import Path
from typing import Dict, Any

DEFAULT_CONFIG = {
    "active_detector": "yolo",
    "detectors": {
        "scryde": {
            "cross_template": "templates/target_cross.png",
            "cross_threshold": 0.8,
            "ocr_lang": "eng",
            "ocr_psm": 7,
            "hp_text_regex": r"(?:\d{1,3}\.\d{2})\s*%",
            "player_color_full_hex": "#FFD700",
            "player_color_empty_hex": "#000000",
            "player_color_tol": 20,
        },
        "pixel_ratio": {
            "cross_template": "templates/target_cross.png",
            "cross_threshold": 0.8,
            "hp_full_hex": "#FF0000",
            "hp_empty_hex": "#7A0000",
            "color_tol": 20,
        },
        "yolo": {
            # optional adapter spec: "module:callable" (example "src.hp_analyzer:analyze_frame")
            "adapter": ""
        },
    },
}


class Config:
    def __init__(self, path: str = "config/target_detection.json"):
        self.path = Path(path)
        if not self.path.exists():
            self._ensure_parent()
            self.data = DEFAULT_CONFIG.copy()
            self.save()
        else:
            self.load()

    def _ensure_parent(self):
        if not self.path.parent.exists():
            self.path.parent.mkdir(parents=True, exist_ok=True)

    def load(self):
        with open(self.path, "r", encoding="utf-8") as f:
            self.data = json.load(f)

    def save(self):
        self._ensure_parent()
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(self.data, f, indent=2)

    def get(self, key, default=None):
        return self.data.get(key, default)

    def set_active_detector(self, name: str):
        self.data["active_detector"] = name
        self.save()

    def get_detector_config(self, name: str):
        return self.data.get("detectors", {}).get(name, {})
