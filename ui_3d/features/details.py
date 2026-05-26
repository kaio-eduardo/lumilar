from __future__ import annotations

import math

from data import consumption_color_name
from ui_3d.floor_mesh import normalize_texture_mode


def room_detail_text(room: dict) -> str:
    appliance_lines = room["appliances"] or ["Sem eletrodomesticos cadastrados."]
    room["floor_texture_mode"] = normalize_texture_mode(room.get("floor_texture_mode"))
    return (
        f"{room['room_name']}\n"
        f"Total: {room['monthly_kwh']:.1f} kWh/mes\n"
        f"Nivel: {consumption_color_name(room['monthly_kwh'])}\n"
        f"Aparelhos: {len(room['appliance_items'])}\n"
        f"Pos: X {room['x']:.2f}, Z {room['z']:.2f}\n"
        f"Tamanho: {room['width']:.2f} x {room['depth']:.2f} m\n\n"
        f"Cor: {room.get('color', '#c4d2e2')}\n"
        f"Textura: {room.get('floor_texture') or 'sem textura'}\n"
        f"Modo textura: {room['floor_texture_mode']}\n\n"
        + "\n".join(appliance_lines[:8])
    )


def appliance_detail_text(appliance: dict, room: dict) -> str:
    appliance["side_texture_mode"] = normalize_texture_mode(
        appliance.get("side_texture_mode")
    )
    return (
        f"{appliance['name']}\n"
        f"Comodo: {room['room_name']}\n"
        f"Consumo: {appliance['monthly_kwh']:.1f} kWh/mes\n"
        f"Potencia: {appliance['power_watts']:.0f} W\n"
        f"Horas/dia: {appliance['hours_per_day']:.1f}\n"
        f"Pos: X {appliance['x']:.2f}, Z {appliance['z']:.2f}\n"
        f"Dims: {appliance['width']:.2f} x {appliance['depth']:.2f} x {appliance['height']:.2f} m\n"
        f"Cor: {appliance.get('color') or 'consumo'}\n"
        f"Textura: {appliance.get('side_texture') or 'sem textura'}\n"
        f"Modo textura: {appliance['side_texture_mode']}"
    )


def appliance_info_text(appliance: dict, room: dict) -> str:
    return (
        f"Comodo: {room['room_name']}\n"
        f"Consumo: {appliance['monthly_kwh']:.1f} kWh/mes\n"
        f"Potencia: {appliance['power_watts']:.0f} W\n"
        f"Horas por dia: {appliance['hours_per_day']:.1f}\n"
        f"Posicao: X {appliance['x']:.2f}, Z {appliance['z']:.2f}\n"
        f"Dims: {appliance['width']:.2f} x {appliance['depth']:.2f} x {appliance['height']:.2f} m\n\n"
        "Pressione E para fechar."
    )


def focused_appliance_view(appliance_views: list[dict], camera) -> dict | None:
    best_view = None
    best_dot = 0.78
    forward = camera.forward
    camera_pos = camera.world_position
    for view in appliance_views:
        entity = view["entity"]
        dx = entity.world_x - camera_pos.x
        dy = entity.world_y - camera_pos.y
        dz = entity.world_z - camera_pos.z
        distance = math.sqrt(dx * dx + dy * dy + dz * dz)
        if distance > 3.2 or distance <= 0.001:
            continue
        dot = (dx * forward.x + dy * forward.y + dz * forward.z) / distance
        if dot > best_dot:
            best_dot = dot
            best_view = view
    return best_view
