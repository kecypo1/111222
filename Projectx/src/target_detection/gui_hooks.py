# src/target_detection/gui_hooks.py
from .integration import TargetSystemSingleton


def process_frame_and_update_ui(frame, ui_context, search_region=None):
    """
    ui_context - объект с методами update_target_found, update_target_not_found
    Пример: ui_context.update_target_found(name=..., hp=..., is_player=...)
    """
    info = TargetSystemSingleton.detect(frame, search_region=search_region)
    if not info.found:
        if hasattr(ui_context, "update_target_not_found"):
            ui_context.update_target_not_found()
        return info
    if hasattr(ui_context, "update_target_found"):
        ui_context.update_target_found(
            name=info.name,
            hp=info.hp_percent,
            is_player=info.is_player,
            method=info.method,
        )
    return info
