from __future__ import annotations

from config import DEFAULT_ROOM_COLOR
from ui_3d.utils.scene_utils import blend_rgb, parse_hex_color


def heat_color(color, amount: float):
    if amount < 0.5:
        rgb = blend_rgb((61, 153, 91), (232, 170, 58), amount / 0.5)
    else:
        rgb = blend_rgb((232, 170, 58), (210, 73, 66), (amount - 0.5) / 0.5)
    return color.rgb32(*rgb)


def brighten(color, rgb_color, value: int = 28):
    red, green, blue = rgb_color.rgb32
    return color.rgb32(
        min(255, red + value),
        min(255, green + value),
        min(255, blue + value),
    )


def room_floor_color(color, room: dict):
    return color.rgb32(
        *parse_hex_color(room.get("color", DEFAULT_ROOM_COLOR), DEFAULT_ROOM_COLOR)
    )


def appliance_color(color, appliance: dict, fallback):
    value = appliance.get("color", "")
    if value and value.startswith("#") and len(value) == 7:
        return color.rgb32(*parse_hex_color(value, DEFAULT_ROOM_COLOR))
    return fallback


def room_name_scale(room: dict, editing: bool) -> float:
    longest = max((len(part) for part in room["room_name"].split()), default=1)
    fit_by_width = room["width"] / max(1.15, longest * 0.18)
    fit_by_depth = room["depth"] * 0.90
    base = max(1.20, min(2.85, fit_by_width, fit_by_depth))
    return base * (1.50 if editing else 1.42)


def appliance_name_scale(appliance: dict, editing: bool) -> float:
    longest = max((len(part) for part in appliance["name"].split()), default=1)
    footprint = max(appliance["width"], appliance["depth"])
    fit_by_size = max(1.20, footprint * 2.55)
    fit_by_text = 11.0 / max(5.0, longest)
    base = max(1.12, min(2.10, fit_by_size, fit_by_text))
    return base * (1.42 if editing else 1.34)
