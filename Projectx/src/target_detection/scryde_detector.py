# src/target_detection/scryde_detector.py
import cv2
import numpy as np
import pytesseract
import re
from .base import BaseDetector, TargetInfo
from typing import Optional, Tuple
import os


def _hex_to_bgr(hexstr: str) -> Tuple[int, int, int]:
    if not hexstr:
        raise ValueError("Empty hex")
    hexstr = hexstr.lstrip("#")
    if len(hexstr) != 6:
        raise ValueError("Hex must be 6 chars")
    r = int(hexstr[0:2], 16)
    g = int(hexstr[2:4], 16)
    b = int(hexstr[4:6], 16)
    return (b, g, r)


def _color_close(c1, c2, tol=20):
    return all(abs(int(a) - int(b)) <= tol for a, b in zip(c1, c2))


class ScrydeDetector(BaseDetector):
    name = "scryde"

    def __init__(self, config):
        super().__init__(config or {})
        self.cfg = config or {}
        det_cfg = self.cfg
        self.template_path = det_cfg.get("cross_template")
        self.cross_threshold = det_cfg.get("cross_threshold", 0.8)
        self.ocr_lang = det_cfg.get("ocr_lang", "eng")
        self.ocr_psm = det_cfg.get("ocr_psm", 7)
        self.hp_text_regex = re.compile(
            det_cfg.get("hp_text_regex", r"(\d{1,3}\.\d{2})\s*%")
        )
        self.player_full_hex = det_cfg.get("player_color_full_hex")
        self.player_empty_hex = det_cfg.get("player_color_empty_hex")
        self.player_tol = int(det_cfg.get("player_color_tol", 20))
        # load template if exists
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
        min_val, max_val, min_loc, max_loc = cv2.minMaxLoc(res)
        if max_val >= self.cross_threshold:
            th, tw = self.template.shape[:2]
            return (max_loc[0], max_loc[1], tw, th)
        return None

    def _ocr_hp(self, roi_bgr) -> Optional[float]:
        # Preprocess: convert to grayscale + threshold to help OCR on white text on colored background
        config_o = f"--psm {self.ocr_psm} -l {self.ocr_lang}"
        gray = cv2.cvtColor(roi_bgr, cv2.COLOR_BGR2GRAY)
        # adaptive threshold can help
        _, th = cv2.threshold(gray, 150, 255, cv2.THRESH_BINARY)
        text = pytesseract.image_to_string(th, config=config_o)
        if not text:
            return None
        m = self.hp_text_regex.search(text)
        if not m:
            # try to extract digits with comma or lack of decimals
            m2 = re.search(r"(\d{1,3}(?:[.,]\d{1,2})?)\s*%", text)
            if m2:
                s = m2.group(1).replace(",", ".")
                try:
                    return float(s)
                except:
                    return None
            return None
        try:
            return float(m.group(1))
        except:
            return None

    def _detect_player_by_colors(self, roi_bgr) -> Optional[bool]:
        # We search for presence of either full or empty CP color in roi (any pixel within tolerance)
        if not (self.player_full_hex or self.player_empty_hex):
            return None
        b_full = _hex_to_bgr(self.player_full_hex) if self.player_full_hex else None
        b_empty = _hex_to_bgr(self.player_empty_hex) if self.player_empty_hex else None
        h, w = roi_bgr.shape[:2]
        # sample every few pixels to speed up
        step = max(1, min(w, h) // 100)
        for y in range(0, h, step):
            for x in range(0, w, step):
                px = tuple(int(c) for c in roi_bgr[y, x])
                if b_full and _color_close(px, b_full, self.player_tol):
                    return True
                if b_empty and _color_close(px, b_empty, self.player_tol):
                    return True
        return False

    def detect(self, frame, search_region=None):
        # expects BGR frame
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
        # cross returned coords within roi
        cx, cy, tw, th = cross
        # Expand detected box to whole target window area (tunable)
        pad_x = int(tw * 3)
        pad_y = int(th * 3)
        tx = max(0, cx - pad_x)
        ty = max(0, cy - pad_y)
        tw2 = min(w0 - tx, tw + pad_x * 2)
        th2 = min(h0 - ty, th + pad_y * 2)
        # absolute bbox
        bbox_abs = (x0 + tx, y0 + ty, tw2, th2)
        target_roi = frame[y0 + ty : y0 + ty + th2, x0 + tx : x0 + tx + tw2]
        hp = self._ocr_hp(target_roi)
        is_player = self._detect_player_by_colors(target_roi)
        name = None
        # optional: try OCR for name — we assume name is top area; here we attempt
        try:
            top_h = max(6, int(th2 * 0.25))
            name_roi = target_roi[0:top_h, :]
            name_text = pytesseract.image_to_string(name_roi, config=f"--psm 7 -l eng")
            if name_text:
                name_text = name_text.strip()
                if name_text:
                    name = name_text
        except Exception:
            name = None

        return TargetInfo(
            found=True,
            bbox=bbox_abs,
            hp_percent=hp,
            name=name,
            is_player=is_player,
            method=self.name,
            meta={"ocr_hp_raw": hp, "cross": cross},
        )
