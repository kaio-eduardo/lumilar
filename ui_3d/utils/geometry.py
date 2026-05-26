from __future__ import annotations

import math

from config import MIN_ROOM_SIZE, ROOM_BOUNDARY_PADDING
from ui_3d.utils.scene_utils import clamp_value


RoomState = tuple[float, float, float, float]


def build_scene_frame(
    rooms: list[dict], padding: float = ROOM_BOUNDARY_PADDING
) -> tuple[dict, dict]:
    frame = {"center_x": 0.0, "center_z": 0.0, "width": 7.0, "depth": 7.0}
    bounds = {"min_x": 0.0, "max_x": 0.0, "min_z": 0.0, "max_z": 0.0}
    update_scene_frame(rooms, frame, bounds, padding)
    return frame, bounds


def update_scene_frame(
    rooms: list[dict],
    frame: dict,
    bounds: dict,
    padding: float = ROOM_BOUNDARY_PADDING,
) -> None:
    min_x = min(room["x"] - room["width"] / 2 for room in rooms)
    max_x = max(room["x"] + room["width"] / 2 for room in rooms)
    min_z = min(room["z"] - room["depth"] / 2 for room in rooms)
    max_z = max(room["z"] + room["depth"] / 2 for room in rooms)
    frame["width"] = max(7.0, max_x - min_x + 3.0)
    frame["depth"] = max(7.0, max_z - min_z + 3.0)
    frame["center_x"] = (min_x + max_x) / 2
    frame["center_z"] = (min_z + max_z) / 2
    sync_scene_bounds(frame, bounds, padding)


def sync_scene_bounds(
    frame: dict, bounds: dict, padding: float = ROOM_BOUNDARY_PADDING
) -> None:
    bounds["min_x"] = frame["center_x"] - frame["width"] / 2 + padding
    bounds["max_x"] = frame["center_x"] + frame["width"] / 2 - padding
    bounds["min_z"] = frame["center_z"] - frame["depth"] / 2 + padding
    bounds["max_z"] = frame["center_z"] + frame["depth"] / 2 - padding


def room_edges(room: dict) -> tuple[float, float, float, float]:
    return (
        room["x"] - room["width"] / 2,
        room["x"] + room["width"] / 2,
        room["z"] - room["depth"] / 2,
        room["z"] + room["depth"] / 2,
    )


def room_at_position(rooms: list[dict], x: float, z: float) -> dict | None:
    for room in rooms:
        left, right, back, front = room_edges(room)
        if left <= x <= right and back <= z <= front:
            return room
    return None


def room_overlap_area(room: dict, rooms: list[dict]) -> float:
    left, right, back, front = room_edges(room)
    total = 0.0
    for other in rooms:
        if other["room_id"] == room["room_id"]:
            continue
        other_left, other_right, other_back, other_front = room_edges(other)
        overlap_width = min(right, other_right) - max(left, other_left)
        overlap_depth = min(front, other_front) - max(back, other_back)
        if overlap_width > 0 and overlap_depth > 0:
            total += overlap_width * overlap_depth
    return total


def room_overlaps_other(room: dict, rooms: list[dict]) -> bool:
    return room_overlap_area(room, rooms) > 0.001


def room_layout_overlaps(
    room: dict,
    rooms: list[dict],
    x: float,
    z: float,
    width: float,
    depth: float,
    padding: float = 0.0,
) -> bool:
    left = x - width / 2
    right = x + width / 2
    back = z - depth / 2
    front = z + depth / 2
    for other in rooms:
        if other["room_id"] == room["room_id"]:
            continue
        other_left, other_right, other_back, other_front = room_edges(other)
        if (
            left < other_right + padding
            and right > other_left - padding
            and back < other_front + padding
            and front > other_back - padding
        ):
            return True
    return False


def clamp_room_move(
    room: dict, rooms: list[dict], requested_x: float, requested_z: float, previous_state
) -> tuple[float, float]:
    previous_x, previous_z, width, depth = previous_state
    travel_distance = math.hypot(requested_x - previous_x, requested_z - previous_z)
    steps = max(8, min(96, int(travel_distance / 0.08) + 1))
    hit_t = None
    for step in range(1, steps + 1):
        t = step / steps
        test_x = previous_x + (requested_x - previous_x) * t
        test_z = previous_z + (requested_z - previous_z) * t
        if room_layout_overlaps(room, rooms, test_x, test_z, width, depth):
            hit_t = t
            break
    if hit_t is None:
        return (requested_x, requested_z)

    low = 0.0
    high = hit_t
    for _ in range(16):
        mid = (low + high) / 2
        test_x = previous_x + (requested_x - previous_x) * mid
        test_z = previous_z + (requested_z - previous_z) * mid
        if room_layout_overlaps(room, rooms, test_x, test_z, width, depth):
            high = mid
        else:
            low = mid
    return (
        previous_x + (requested_x - previous_x) * low,
        previous_z + (requested_z - previous_z) * low,
    )


def clamp_room_resize(
    room: dict,
    rooms: list[dict],
    anchor_x: float,
    anchor_z: float,
    requested_width: float,
    requested_depth: float,
    previous_state,
) -> tuple[float, float]:
    requested_width = max(MIN_ROOM_SIZE, requested_width)
    requested_depth = max(MIN_ROOM_SIZE, requested_depth)
    requested_x = anchor_x + requested_width / 2
    requested_z = anchor_z + requested_depth / 2
    if not room_layout_overlaps(
        room, rooms, requested_x, requested_z, requested_width, requested_depth
    ):
        return (requested_width, requested_depth)

    previous_width = previous_state[2]
    previous_depth = previous_state[3]
    low = 0.0
    high = 1.0
    for _ in range(16):
        mid = (low + high) / 2
        test_width = previous_width + (requested_width - previous_width) * mid
        test_depth = previous_depth + (requested_depth - previous_depth) * mid
        test_x = anchor_x + test_width / 2
        test_z = anchor_z + test_depth / 2
        if room_layout_overlaps(room, rooms, test_x, test_z, test_width, test_depth):
            high = mid
        else:
            low = mid
    return (
        previous_width + (requested_width - previous_width) * low,
        previous_depth + (requested_depth - previous_depth) * low,
    )


def clamp_room_center_to_bounds(room: dict, bounds: dict) -> None:
    half_width = room["width"] / 2
    half_depth = room["depth"] / 2
    room["x"] = clamp_value(
        room["x"],
        bounds["min_x"] + half_width,
        bounds["max_x"] - half_width,
    )
    room["z"] = clamp_value(
        room["z"],
        bounds["min_z"] + half_depth,
        bounds["max_z"] - half_depth,
    )


def capture_room_state(room: dict) -> RoomState:
    return (room["x"], room["z"], room["width"], room["depth"])


def restore_room_state(room: dict, state: RoomState) -> None:
    room["x"], room["z"], room["width"], room["depth"] = state


def clamp_appliance_to_room(appliance: dict, room: dict) -> None:
    max_x_offset = max(0.0, room["width"] / 2 - appliance["width"] / 2)
    max_z_offset = max(0.0, room["depth"] / 2 - appliance["depth"] / 2)
    appliance["x"] = clamp_value(appliance["x"], -max_x_offset, max_x_offset)
    appliance["z"] = clamp_value(appliance["z"], -max_z_offset, max_z_offset)
