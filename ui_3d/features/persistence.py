from __future__ import annotations

from data import update_appliance_layout, update_room_layout


def persist_room_layout(room: dict) -> None:
    update_room_layout(
        room["room_id"], room["x"], room["z"], room["width"], room["depth"]
    )


def persist_appliance_layout(appliance: dict) -> None:
    update_appliance_layout(
        appliance["id"],
        appliance["x"],
        appliance["z"],
        appliance["width"],
        appliance["depth"],
        appliance["height"],
    )


def mark_room_layout_clean(view: dict, overlap_area) -> None:
    room = view["data"]
    view["resize_anchor"] = None
    view["last_good"] = room.capture_layout()
    view["last_overlap"] = overlap_area(room)


def save_room_view(view: dict, overlap_area) -> None:
    mark_room_layout_clean(view, overlap_area)
    persist_room_layout(view["data"])
    for appliance_view in view["appliance_views"]:
        persist_appliance_layout(appliance_view["data"])


def save_appliance_view(view: dict) -> None:
    persist_appliance_layout(view["data"])
