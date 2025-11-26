# src/target_detection/pixel_ratio_detector.py
import cv2
import numpy as np
from .base import BaseDetector, TargetInfo
from typing import Optional, Tuple
import os


def _hex_to_bgr(hexstr: str):
    hexstr = hexstr.lstrip("#")
    r = int(hexstr[0:2], 16)
    g = int(hexstr[2:4], 16)
    b = int(hexstr[4:6], 16)
    return (b, g, r)


def _color_close(c1, c2, tol=20):
    return all(abs(int(a) - int(b)) <= tol for a, b in zip(c1, c2))


class PixelRatioDetector(BaseDetector):
    name = "pixel_ratio"

    def __init__(self, config):
        super().__init__(config or {})
        det_cfg = self.config or {}
        self.template_path = det_cfg.get("cross_template")
        self.cross_threshold = det_cfg.get("cross_threshold", 0.8)
        self.hp_full_hex = det_cfg.get("hp_full_hex")
        self.hp_empty_hex = det_cfg.get("hp_empty_hex")
        self.color_tol = int(det_cfg.get("color_tol", 20))
        self.template = None
        if self.template_path and os.path.exists(self.template_path):
            self.template = cv2.imread(self.template_path, cv2.IMREAD_UNCHANGED)

    def _find_cross(self, frame_gray):
        if self.template is None:
            return None
        res = cv2.matchTemplate(
            frame_gray,
            cv2.cvtColor(self.template, cv2.COLOR_BGR2GRAY),
            cv2.TM_CCOEFF_NORMED,
        )
        _, max_val, _, max_loc = cv2.minMaxLoc(res)
        if max_val >= self.cross_threshold:
            th, tw = self.template.shape[:2]
            return (max_loc[0], max_loc[1], tw, th)
        return None

    def detect(self, frame, search_region=None):
        h_frame, w_frame = frame.shape[:2]
        x0, y0, w0, h0 = (
            (0, 0, w_frame, h_frame) if search_region is None else search_region
        )
        roi = frame[y0 : y0 + h0, x0 : x0 + w0]
        gray = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
        cross = self._find_cross(gray)
        if cross is None:
            return TargetInfo(
                found=False, method=self.name, meta={"reason": "cross_not_found"}
            )
        cx, cy, tw, th = cross
        # assume HP bar is located relative to cross: user should fine tune offsets; using heuristic here:
        bar_x = max(0, cx - int(tw * 1.5))
        bar_y = min(roi.shape[0] - 1, cy + th + 3)
        bar_w = min(roi.shape[1] - bar_x, int(tw * 4))
        bar_h = max(3, int(th * 0.4))
        bar = roi[bar_y : bar_y + bar_h, bar_x : bar_x + bar_w]
        if bar.size == 0:
            return TargetInfo(
                found=True,
                bbox=(x0 + cx, y0 + cy, tw, th),
                hp_percent=None,
                method=self.name,
                meta={"reason": "bar_out_of_bounds"},
            )
        b_full = _hex_to_bgr(self.hp_full_hex) if self.hp_full_hex else None
        b_empty = _hex_to_bgr(self.hp_empty_hex) if self.hp_empty_hex else None
        # count pixels close to full and empty
        full_count = 0
        empty_count = 0
        total = bar.shape[0] * bar.shape[1]
        for px in bar.reshape(-1, 3):
            pxt = tuple(int(c) for c in px)
            if b_full and _color_close(pxt, b_full, self.color_tol):
                full_count += 1
            elif b_empty and _color_close(pxt, b_empty, self.color_tol):
                empty_count += 1
        denom = full_count + empty_count
        hp_percent = None
        if denom > 0:
            hp_percent = (full_count / denom) * 100.0
        # name detection not implemented here — can add OCR similar to scryde if needed
        return TargetInfo(
            found=True,
            bbox=(x0 + cx, y0 + cy, tw, th),
            hp_percent=hp_percent,
            name=None,
            is_player=None,
            method=self.name,
            meta={"full": full_count, "empty": empty_count, "total_sampled": denom},
        )
