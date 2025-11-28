# Simplified replacement GUI integrating TargetSystem for target detection,
# HP display and simple Event Controller actions.
#
# NOTE: This file is intended to be a drop-in replacement. It expects that
# - the package src.target_detection exists (see Projectx/src/target_detection/)
# - screen_capture.get_screenshot() exists and returns a BGR numpy image
# - arduino_controller.ArduinoController class exists (used to send actions)
# - area_selector.select_area() optionally exists for selecting search region
#
# If some helpers are missing in your original project, adjust imports accordingly.

import threading
import time
import tkinter as tk
from tkinter import ttk, messagebox
import cv2
import numpy as np
import json
import os
import logging

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)

# Imports from your project
try:
    from src.target_detection.integration import TargetSystemSingleton
except Exception:
    TargetSystemSingleton = None
    logger.warning(
        "Target detection integration not found. Install target_detection package first."
    )

try:
    from src import screen_capture
except Exception:
    screen_capture = None
    logger.warning("screen_capture module not found in src.")

try:
    from src import area_selector
except Exception:
    area_selector = None

try:
    from src.arduino_controller import ArduinoController
except Exception:
    ArduinoController = None
    logger.warning("arduino_controller.ArduinoController not found in src.")

# Simple Event Controller actions configuration (fallback)
DEFAULT_EVENTS_CFG = {
    "on_alive": {"action_type": "keyboard", "value": "1"},
    "on_dead": {"action_type": "keyboard", "value": "2"},
    "on_player": {"action_type": "keyboard", "value": "3"},
}
CFG_PATH = os.path.join(os.path.dirname(__file__), "events_settings.json")


def load_events_cfg():
    try:
        if os.path.exists(CFG_PATH):
            with open(CFG_PATH, "r", encoding="utf-8") as f:
                return json.load(f)
    except Exception:
        pass
    return DEFAULT_EVENTS_CFG.copy()


def save_events_cfg(cfg):
    try:
        with open(CFG_PATH, "w", encoding="utf-8") as f:
            json.dump(cfg, f, indent=2)
    except Exception as e:
        logger.exception("Failed to save events settings: %s", e)


class MainGUI(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("ProjectX - Target Monitor")
        self.protocol("WM_DELETE_WINDOW", self.on_close)

        # state
        self.running = False
        self.thread = None
        self.search_region = None  # (x,y,w,h) or None
        self.detector_name = None
        self.events_cfg = load_events_cfg()
        self.arduino = ArduinoController() if ArduinoController else None

        # UI
        self._build_ui()

    def _build_ui(self):
        frm = ttk.Frame(self)
        frm.pack(fill="both", expand=True, padx=8, pady=8)

        # Top controls
        ctrl_row = ttk.Frame(frm)
        ctrl_row.pack(fill="x", pady=4)
        self.btn_start = ttk.Button(ctrl_row, text="Start", command=self.start)
        self.btn_start.pack(side="left")
        self.btn_stop = ttk.Button(
            ctrl_row, text="Stop", command=self.stop, state="disabled"
        )
        self.btn_stop.pack(side="left", padx=6)

        self.btn_select_area = ttk.Button(
            ctrl_row, text="Select area", command=self.select_area
        )
        self.btn_select_area.pack(side="left", padx=6)

        self.detector_var = tk.StringVar(value=self._get_active_detector())
        self.detector_select = ttk.Combobox(
            ctrl_row,
            textvariable=self.detector_var,
            values=self._list_detectors(),
            state="readonly",
            width=12,
        )
        self.detector_select.pack(side="right")
        ttk.Label(ctrl_row, text="Detector:").pack(side="right", padx=(0, 4))

        # Info labels
        info_row = ttk.Frame(frm)
        info_row.pack(fill="x", pady=6)
        ttk.Label(info_row, text="Target:").grid(row=0, column=0, sticky="w")
        self.lbl_name = ttk.Label(info_row, text="—")
        self.lbl_name.grid(row=0, column=1, sticky="w", padx=6)

        ttk.Label(info_row, text="HP:").grid(row=1, column=0, sticky="w")
        self.lbl_hp = ttk.Label(info_row, text="—")
        self.lbl_hp.grid(row=1, column=1, sticky="w", padx=6)

        ttk.Label(info_row, text="Player:").grid(row=2, column=0, sticky="w")
        self.lbl_player = ttk.Label(info_row, text="—")
        self.lbl_player.grid(row=2, column=1, sticky="w", padx=6)

        ttk.Label(info_row, text="Method:").grid(row=3, column=0, sticky="w")
        self.lbl_method = ttk.Label(info_row, text="—")
        self.lbl_method.grid(row=3, column=1, sticky="w", padx=6)

        # Events config button
        btn_row = ttk.Frame(frm)
        btn_row.pack(fill="x", pady=6)
        self.btn_events = ttk.Button(
            btn_row, text="Events Settings", command=self.open_events_settings
        )
        self.btn_events.pack(side="left")

    def _get_active_detector(self):
        try:
            if TargetSystemSingleton:
                return TargetSystemSingleton.get_active_detector_name()
        except Exception:
            pass
        return "yolo"

    def _list_detectors(self):
        try:
            if TargetSystemSingleton:
                # attempt to introspect registry (fallback simple list)
                reg = TargetSystemSingleton.registry
                return reg.list_detectors()
        except Exception:
            pass
        return ["yolo", "scryde", "pixel_ratio"]

    def select_area(self):
        if area_selector and hasattr(area_selector, "select_area"):
            sel = area_selector.select_area()
            if sel:
                self.search_region = sel  # expect tuple (x,y,w,h)
                messagebox.showinfo("Area selected", f"Region: {self.search_region}")
        else:
            messagebox.showwarning(
                "Not available", "Area selection not available (area_selector missing)."
            )

    def start(self):
        if not TargetSystemSingleton:
            messagebox.showerror("Not ready", "Target detection module not loaded.")
            return
        self.running = True
        self.btn_start.config(state="disabled")
        self.btn_stop.config(state="normal")
        # choose detector
        chosen = self.detector_var.get()
        try:
            TargetSystemSingleton.set_active_detector(chosen)
        except Exception:
            pass
        # start loop
        self.thread = threading.Thread(target=self._loop, daemon=True)
        self.thread.start()

    def stop(self):
        self.running = False
        self.btn_start.config(state="normal")
        self.btn_stop.config(state="disabled")

    def _update_ui_from_info(self, info):
        if not info or not info.found:
            self.lbl_name.config(text="—")
            self.lbl_hp.config(text="—")
            self.lbl_player.config(text="—")
            self.lbl_method.config(text="—")
            return
        name = info.name or "—"
        hp = f"{info.hp_percent:.2f}%" if (info.hp_percent is not None) else "N/A"
        is_player = (
            "Yes" if info.is_player else "No" if info.is_player is not None else "?"
        )
        method = info.method or "—"
        self.lbl_name.config(text=name)
        self.lbl_hp.config(text=hp)
        self.lbl_player.config(text=is_player)
        self.lbl_method.config(text=method)

    def _handle_events(self, info):
        # Simple mapping: if player -> on_player, elif hp>0 -> on_alive, elif hp==0 -> on_dead
        if not info or not info.found:
            return
        try:
            cfg = self.events_cfg
            action = None
            if info.is_player:
                action = cfg.get("on_player")
            elif info.hp_percent is not None:
                if info.hp_percent > 0:
                    action = cfg.get("on_alive")
                elif info.hp_percent == 0:
                    action = cfg.get("on_dead")
            if action:
                # execute action via ArduinoController if available
                if self.arduino:
                    # action structure: {"action_type":"keyboard"|"mouse"|"custom", "value": "..."}
                    a_type = action.get("action_type")
                    val = action.get("value")
                    if a_type == "keyboard":
                        self.arduino.send_key(val)
                    elif a_type == "mouse":
                        # val could be dict like {"x":..,"y":..,"button":"left"}
                        if isinstance(val, dict):
                            self.arduino.send_mouse(
                                val.get("x"), val.get("y"), val.get("button", "left")
                            )
                    elif a_type == "custom":
                        # leave for future: custom script
                        pass
                else:
                    logger.info(
                        "Action triggered: %s (ArduinoController missing)", action
                    )
        except Exception:
            logger.exception("Error handling events")

    def _loop(self):
        logger.info("Starting capture loop")
        while self.running:
            try:
                # acquire frame
                frame = None
                if screen_capture and hasattr(screen_capture, "get_screenshot"):
                    frame = screen_capture.get_screenshot()
                else:
                    # fallback: no screenshot functionality available
                    logger.warning("No screen capture function available; sleeping...")
                    time.sleep(0.5)
                    continue

                # perform detection
                info = None
                try:
                    info = TargetSystemSingleton.detect(
                        frame, search_region=self.search_region
                    )
                except Exception:
                    logger.exception("TargetSystem detect failed")
                    info = None

                # update UI (must be in main thread)
                self.after(0, self._update_ui_from_info, info)
                # handle actions (in background thread is ok)
                self._handle_events(info)

                time.sleep(0.1)  # ~10 FPS
            except Exception:
                logger.exception("Loop error")
                time.sleep(0.5)
        logger.info("Capture loop ended")

    def open_events_settings(self):
        EventsSettingsWindow(self, self.events_cfg, on_save=self._events_saved)

    def _events_saved(self, cfg):
        self.events_cfg = cfg
        save_events_cfg(cfg)

    def on_close(self):
        self.stop()
        self.destroy()


class EventsSettingsWindow(tk.Toplevel):
    def __init__(self, parent, cfg, on_save=None):
        super().__init__(parent)
        self.title("Events Settings")
        self.cfg = cfg.copy()
        self.on_save = on_save
        self._build_ui()

    def _build_ui(self):
        frm = ttk.Frame(self)
        frm.pack(fill="both", expand=True, padx=8, pady=8)

        ttk.Label(frm, text="On Alive:").grid(row=0, column=0, sticky="w")
        self.alive_entry = ttk.Entry(frm, width=30)
        self.alive_entry.grid(row=0, column=1, sticky="w")
        self.alive_entry.insert(0, self.cfg.get("on_alive", {}).get("value", ""))

        ttk.Label(frm, text="On Dead:").grid(row=1, column=0, sticky="w")
        self.dead_entry = ttk.Entry(frm, width=30)
        self.dead_entry.grid(row=1, column=1, sticky="w")
        self.dead_entry.insert(0, self.cfg.get("on_dead", {}).get("value", ""))

        ttk.Label(frm, text="On Player:").grid(row=2, column=0, sticky="w")
        self.player_entry = ttk.Entry(frm, width=30)
        self.player_entry.grid(row=2, column=1, sticky="w")
        self.player_entry.insert(0, self.cfg.get("on_player", {}).get("value", ""))

        btn_row = ttk.Frame(frm)
        btn_row.grid(row=3, column=0, columnspan=2, pady=8)
        ttk.Button(btn_row, text="Save", command=self._save).pack(side="left", padx=6)
        ttk.Button(btn_row, text="Cancel", command=self.destroy).pack(
            side="left", padx=6
        )

    def _save(self):
        # Minimal: store keyboard keycodes as strings
        self.cfg["on_alive"] = {
            "action_type": "keyboard",
            "value": self.alive_entry.get(),
        }
        self.cfg["on_dead"] = {
            "action_type": "keyboard",
            "value": self.dead_entry.get(),
        }
        self.cfg["on_player"] = {
            "action_type": "keyboard",
            "value": self.player_entry.get(),
        }
        if self.on_save:
            self.on_save(self.cfg)
        self.destroy()


if __name__ == "__main__":
    app = MainGUI()
    app.mainloop()
