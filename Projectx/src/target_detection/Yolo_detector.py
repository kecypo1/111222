# src/target_detection/yolo_detector.py
import numpy as np
import logging
from .base import BaseDetector, TargetInfo

# Попытки найти существующую функцию анализа HP в проекте.
# Отредактируйте этот список под ваши реальные модули/функции.
POSSIBLE_IMPORTS = [
    (
        "..hp_analyzer",
        "analyze_frame",
    ),  # src/hp_analyzer.py -> analyze_frame(frame, region, cfg)
    ("..hp_analyzer.core", "analyze_frame"),
    ("..analyzers.hp", "analyze_frame"),
    ("..yolo_wrapper", "run_yolo_on_frame"),  # возможный wrapper
]

_run_fn = None
for mod, fn in POSSIBLE_IMPORTS:
    try:
        m = __import__(mod, fromlist=[fn])
        _run_fn = getattr(m, fn)
        logging.getLogger(__name__).info(f"YoloDetector bound to {mod}.{fn}")
        break
    except Exception:
        _run_fn = None


class YoloDetector(BaseDetector):
    name = "yolo"

    def __init__(self, config):
        super().__init__(config or {})
        if _run_fn is None:
            logging.getLogger(__name__).warning(
                "YOLO wrapper/analyzer function not found. Please point yolo adapter to your analyzer."
            )

    def detect(self, frame, search_region=None):
        if _run_fn is None:
            raise RuntimeError(
                "YOLO analyzer function is not available. Edit yolo_detector import or provide function path in config."
            )
        # Мы ожидаем, что ваша функция вернёт словарь с ключами: found,bbox,hp_percent,name,is_player,meta
        result = _run_fn(frame, region=search_region, cfg=self.config)
        # Кейс: если ваша функция возвращает другой набор ключей — подправьте здесь.
        return TargetInfo(
            found=result.get("found", False),
            bbox=result.get("bbox"),
            hp_percent=result.get("hp_percent"),
            name=result.get("name"),
            is_player=result.get("is_player"),
            method=self.name,
            meta=result.get("meta", {}),
        )
