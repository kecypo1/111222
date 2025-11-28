# HP Analyzer compatibility wrapper
#
# This file provides a single stable entrypoint analyze_frame(...) that returns a
# normalized dict:
# {
#   "found": bool,
#   "bbox": (x,y,w,h) | None,
#   "hp_percent": float | None,
#   "name": str | None,
#   "is_player": bool | None,
#   "meta": dict
# }
#
# The adapter will try to call an existing analyzer function in this module if present.
# If you have older analyzer functions, adapt the call below to call them.

import logging
from typing import Optional, Tuple, Dict, Any

logger = logging.getLogger(__name__)


# If your project already implements analyze_frame(...) here, keep it.
# Otherwise, this function acts as a fallback stub and can be replaced by your logic.
def analyze_frame(frame, region=None, cfg=None) -> Dict[str, Any]:
    """
    Analyze the provided BGR frame (numpy array) and return normalized target info.
    This is a compatibility function expected by the target_detection adapter.
    Replace the internal logic with calls to your working detector if you have one.
    """
    try:
        # If you have an existing function like detect_target(frame, region), call it here.
        # Example (uncomment & adapt):
        # found, hp = detect_target(frame, region)
        # return {"found": bool(found), "bbox": None, "hp_percent": float(hp) if hp is not None else None,
        #         "name": None, "is_player": None, "meta": {}}
        #
        # Fallback: no detection implemented here — return not found
        return {
            "found": False,
            "bbox": None,
            "hp_percent": None,
            "name": None,
            "is_player": None,
            "meta": {},
        }
    except Exception as e:
        logger.exception("analyze_frame failed")
        return {
            "found": False,
            "bbox": None,
            "hp_percent": None,
            "name": None,
            "is_player": None,
            "meta": {"error": str(e)},
        }
