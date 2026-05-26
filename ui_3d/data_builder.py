from __future__ import annotations

from config import DEFAULT_ROOM_COLOR, DEFAULT_ROOM_TEXTURE, DEFAULT_TEXTURE_MODE
from data import (
    appliance_breakdown_by_room,
    fetch_appliances,
    fetch_room_totals,
    fetch_rooms,
)
from ui_3d.features.entities.room import RoomEntity


def build_visualization_data() -> list[RoomEntity]:
    totals = fetch_room_totals()
    breakdown = appliance_breakdown_by_room()
    rooms = fetch_rooms()
    appliances = fetch_appliances()
    room_layouts = {room["id"]: room for room in rooms}
    room_ids_by_name = {room["name"]: room["id"] for room in rooms}
    appliances_by_room: dict[int, list[dict]] = {room["id"]: [] for room in rooms}
    for appliance in appliances:
        appliances_by_room.setdefault(appliance["room_id"], []).append(appliance)

    top_appliances: dict[int, str] = {}
    for appliance in sorted(
        appliances, key=lambda item: item["monthly_kwh"], reverse=True
    ):
        room_id = room_ids_by_name.get(appliance["room_name"])
        if room_id is not None and room_id not in top_appliances:
            top_appliances[room_id] = appliance["name"]

    return [
        RoomEntity(
            {
                "room_id": item["room_id"],
                "room_name": item["room_name"],
                "monthly_kwh": item["monthly_kwh"],
                "appliances": breakdown.get(item["room_id"], []),
                "appliance_items": appliances_by_room.get(item["room_id"], []),
                "top_appliance": top_appliances.get(item["room_id"], "Sem aparelho"),
                "x": room_layouts[item["room_id"]]["x"],
                "z": room_layouts[item["room_id"]]["z"],
                "width": room_layouts[item["room_id"]]["width"],
                "depth": room_layouts[item["room_id"]]["depth"],
                "color": room_layouts[item["room_id"]].get(
                    "color", DEFAULT_ROOM_COLOR
                ),
                "floor_texture": room_layouts[item["room_id"]].get(
                    "floor_texture", DEFAULT_ROOM_TEXTURE
                ),
                "floor_texture_mode": room_layouts[item["room_id"]].get(
                    "floor_texture_mode", DEFAULT_TEXTURE_MODE
                ),
            }
        )
        for item in totals
    ]
