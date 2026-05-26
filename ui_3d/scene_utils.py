from __future__ import annotations


def parse_hex_color(value: str, fallback: str) -> tuple[int, int, int]:
    value = value if value and value.startswith("#") and len(value) == 7 else fallback
    return (int(value[1:3], 16), int(value[3:5], 16), int(value[5:7], 16))


def blend_rgb(
    start: tuple[int, int, int], end: tuple[int, int, int], amount: float
) -> tuple[int, int, int]:
    amount = max(0.0, min(1.0, amount))
    return tuple(
        round(start[index] + (end[index] - start[index]) * amount)
        for index in range(3)
    )


def clamp_value(value: float, minimum: float, maximum: float) -> float:
    return max(minimum, min(maximum, value))


def texture_scale_for_mode(
    texture_mode: str, repeat_scale: tuple[float, float]
) -> tuple[float, float]:
    if texture_mode == "stretch":
        return (1, 1)
    return repeat_scale
