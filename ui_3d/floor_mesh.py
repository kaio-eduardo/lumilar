from __future__ import annotations

from config import DEFAULT_TEXTURE_MODE


TEXTURE_MODES = ("repeat", "stretch")


def normalize_texture_mode(value: str | None) -> str:
    value = (value or DEFAULT_TEXTURE_MODE).strip().lower()
    return value if value in TEXTURE_MODES else DEFAULT_TEXTURE_MODE


def room_texture_repeat_scale(room: dict) -> tuple[float, float]:
    return (max(1, round(room["width"])), max(1, round(room["depth"])))


def make_room_floor_model(room: dict, mesh_type):
    u_scale, v_scale = (
        (1, 1)
        if normalize_texture_mode(room.get("floor_texture_mode")) == "stretch"
        else room_texture_repeat_scale(room)
    )
    vertices = [
        (-0.5, 0.5, -0.5),
        (-0.5, 0.5, 0.5),
        (0.5, 0.5, 0.5),
        (0.5, 0.5, -0.5),
        (-0.5, -0.5, -0.5),
        (0.5, -0.5, -0.5),
        (0.5, -0.5, 0.5),
        (-0.5, -0.5, 0.5),
        (-0.5, -0.5, 0.5),
        (0.5, -0.5, 0.5),
        (0.5, 0.5, 0.5),
        (-0.5, 0.5, 0.5),
        (0.5, -0.5, -0.5),
        (-0.5, -0.5, -0.5),
        (-0.5, 0.5, -0.5),
        (0.5, 0.5, -0.5),
        (-0.5, -0.5, -0.5),
        (-0.5, -0.5, 0.5),
        (-0.5, 0.5, 0.5),
        (-0.5, 0.5, -0.5),
        (0.5, -0.5, 0.5),
        (0.5, -0.5, -0.5),
        (0.5, 0.5, -0.5),
        (0.5, 0.5, 0.5),
    ]
    triangles = [
        (0, 1, 2),
        (0, 2, 3),
        (4, 5, 6),
        (4, 6, 7),
        (8, 9, 10),
        (8, 10, 11),
        (12, 13, 14),
        (12, 14, 15),
        (16, 17, 18),
        (16, 18, 19),
        (20, 21, 22),
        (20, 22, 23),
    ]
    uvs = [
        (0, 0),
        (0, v_scale),
        (u_scale, v_scale),
        (u_scale, 0),
        (0, 0),
        (1, 0),
        (1, 1),
        (0, 1),
        (0, 0),
        (1, 0),
        (1, 1),
        (0, 1),
        (0, 0),
        (1, 0),
        (1, 1),
        (0, 1),
        (0, 0),
        (1, 0),
        (1, 1),
        (0, 1),
        (0, 0),
        (1, 0),
        (1, 1),
        (0, 1),
    ]
    normals = (
        [(0, 1, 0)] * 4
        + [(0, -1, 0)] * 4
        + [(0, 0, 1)] * 4
        + [(0, 0, -1)] * 4
        + [(-1, 0, 0)] * 4
        + [(1, 0, 0)] * 4
    )
    return mesh_type(vertices=vertices, triangles=triangles, uvs=uvs, normals=normals)
