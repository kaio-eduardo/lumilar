from __future__ import annotations

from config import LOW_LIMIT_KWH, MEDIUM_LIMIT_KWH


def chart_footprint(appliance: dict) -> tuple[float, float]:
    return (
        max(0.18, appliance["width"] * 0.86),
        max(0.18, appliance["depth"] * 0.86),
    )


def device_chart_height(np_module, appliance: dict, max_device_kwh: float) -> float:
    return float(
        np_module.interp(
            [appliance["monthly_kwh"]],
            [0, max_device_kwh],
            [0.55, 4.25],
        )[0]
    )


def usage_level(monthly_kwh: float) -> str:
    if monthly_kwh < LOW_LIMIT_KWH:
        return "LOW"
    if monthly_kwh < MEDIUM_LIMIT_KWH:
        return "MEDIUM"
    return "HIGH"


def chart_value_text(appliance: dict) -> str:
    return f"{appliance['monthly_kwh']:.1f} kWh/mo\n{usage_level(appliance['monthly_kwh'])}"
