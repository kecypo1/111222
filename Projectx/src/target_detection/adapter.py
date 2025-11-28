# Projectx/src/target_detection/adapter.py
# Адаптер для существующего hp_analyzer. Экспортирует analyze_frame_adapter(frame, region=None, cfg=None)
# который вызывает вашу старую фуфнкцию (если найдена) и возвращает словарь:
# {found:bool, bbox:(x,y,w,h)|None, hp_percent:float|None, name:str|None, is_player:bool|None, meta:dict}

import importlib
import logging
from typing import Any, Dict, Tuple

logger = logging.getLogger(__name__)
# Попытки найти существующую функцию анализа в вашем проекте.
POSSIBLE = [
    ("src.hp_analyzer", "analyze_frame"),
    ("src.hp_analyzer", "analyze"),
    ("src.hp_analyzer", "detect_hp"),
    ("src.hp_analyzer", "run_yolo_on_frame"),
    ("hp_analyzer", "analyze_frame"),
    ("hp_analyzer", "analyze"),
]

_found_fn = None
_found_spec = None
for modname, fname in POSSIBLE:
    try:
        m = importlib.import_module(modname)
        fn = getattr(m, fname, None)
        if fn:
            _found_fn = fn
            _found_spec = f"{modname}:{fname}"
            logger.info(f"Found HP analyzer adapter {modname}.{fname}")
            break
    except Exception:
        continue


def analyze_frame_adapter(frame, region=None, cfg=None) -> Dict[str, Any]:
    """
    Унифицированный вызов для YoloDetector.adapter.
    Если старая функция возвращает нестандартный формат, попробуйте адаптировать здесь.
    Ожидаемый выход: dict с ключами: found,bbox,hp_percent,name,is_player,meta
    """
    if _found_fn is None:
        raise RuntimeError(
            "No existing hp_analyzer function found. Please configure adapter."
        )
    try:
        # Попытаться вызвать найденную функцию с разными сигнатурами
        try:
            res = _found_fn(frame, region=region, cfg=cfg)
        except TypeError:
            try:
                res = _found_fn(frame, region)
            except TypeError:
                res = _found_fn(frame)
        # Если функция возвращает объект/кортеж, постараемся нормализовать
        if isinstance(res, dict):
            return res
        # Примеры возможной нормализации:
        # если вернулся (found, hp_percent)
        if isinstance(res, (list, tuple)):
            out = {}
            if len(res) >= 1:
                out["found"] = bool(res[0])
            if len(res) >= 2:
                out["hp_percent"] = float(res[1]) if res[1] is not None else None
            # остальные поля пустые
            out.setdefault("bbox", None)
            out.setdefault("name", None)
            out.setdefault("is_player", None)
            out.setdefault("meta", {})
            return out
        # Если тип неожиданный, обернуть как meta
        return {
            "found": False,
            "bbox": None,
            "hp_percent": None,
            "name": None,
            "is_player": None,
            "meta": {"raw": res},
        }
    except Exception as e:
        logger.exception("Adapter call failed")
        return {
            "found": False,
            "bbox": None,
            "hp_percent": None,
            "name": None,
            "is_player": None,
            "meta": {"error": str(e)},
        }
