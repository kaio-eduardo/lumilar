from __future__ import annotations

import __main__
import math

from config import (
    LOW_LIMIT_KWH,
    MAX_APPLIANCE_SIZE,
    MEDIUM_LIMIT_KWH,
    MIN_APPLIANCE_SIZE,
    MIN_ROOM_SIZE,
    DEVICE_HOLD_SECONDS,
    ROOM_GAP,
    ROOM_BOUNDARY_PADDING,
    WALK_EYE_HEIGHT,
    WALK_SPEED,
    WALK_TURN_SPEED,
)
from data import (
    appliance_breakdown_by_room,
    consumption_color_name,
    fetch_appliances,
    fetch_room_totals,
    fetch_rooms,
    monthly_kwh,
    update_appliance_layout,
    update_appliance_usage,
    update_room_layout,
)


def build_visualization_data() -> list[dict]:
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
        }
        for item in totals
    ]


def run_3d_view() -> None:
    try:
        import numpy as np
        from ursina import (
            AmbientLight,
            DirectionalLight,
            Draggable,
            Entity,
            Text,
            Ursina,
            application,
            camera,
            color,
            curve,
            held_keys,
            invoke,
            mouse,
            scene,
            time,
            window,
        )
    except ImportError as exc:
        missing = str(exc).split("'")[-2] if "'" in str(exc) else "ursina/numpy"
        print(
            f"Dependência ausente: {missing}. Instale com: python -m pip install -r requirements.txt"
        )
        return

    data = build_visualization_data()
    window.make_editor_gui = lambda: None
    app = Ursina(
        title="Consumo de Energia 3D",
        borderless=False,
        fullscreen=False,
        development_mode=False,
        editor_ui_enabled=False,
        show_ursina_splash=False,
    )
    window.editor_ui = Entity(parent=camera.ui, enabled=False, eternal=True)
    window.color = color.rgb32(36, 41, 51)
    camera.fov = 60

    AmbientLight(color=color.rgba32(145, 145, 145, 255))
    sun = DirectionalLight()
    sun.rotation = (45, -45, 30)

    title = Text(
        text="Consumo mensal por cômodo",
        position=(-0.84, 0.46),
        scale=1.25,
        color=color.rgb32(245, 247, 250),
    )
    info = Text(
        text="Modo passeio: W/A/S/D andam, setas giram, Tab entra na edicao.",
        position=(-0.84, 0.40),
        scale=0.78,
        color=color.rgb32(216, 225, 236),
    )
    detail = Text(
        text="",
        position=(0.35, 0.42),
        scale=0.72,
        color=color.rgb32(245, 247, 250),
    )

    if not data:
        Text(
            text="Nenhum cômodo cadastrado.\nAbra o app principal e cadastre dados primeiro.",
            origin=(0, 0),
            scale=1.4,
            color=color.rgb32(245, 247, 250),
        )
        app.run()
        return

    max_kwh = max(item["monthly_kwh"] for item in data) or 1
    normalized = np.interp(
        [item["monthly_kwh"] for item in data],
        [0, max_kwh],
        [0.35, 5.5],
    )

    def rooms_overlap(first: dict, second: dict, padding: float = ROOM_GAP) -> bool:
        return (
            first["x"] - first["width"] / 2 < second["x"] + second["width"] / 2 + padding
            and first["x"] + first["width"] / 2 > second["x"] - second["width"] / 2 - padding
            and first["z"] - first["depth"] / 2 < second["z"] + second["depth"] / 2 + padding
            and first["z"] + first["depth"] / 2 > second["z"] - second["depth"] / 2 - padding
        )

    def any_room_overlaps() -> bool:
        for index, room in enumerate(data):
            for other in data[index + 1 :]:
                if rooms_overlap(room, other, padding=0.08):
                    return True
        return False

    def pack_rooms_without_overlap() -> None:
        if not any_room_overlaps():
            return
        old_center_x = sum(room["x"] for room in data) / len(data)
        old_center_z = sum(room["z"] for room in data) / len(data)
        max_row_width = max(8.0, math.sqrt(sum(room["width"] * room["depth"] for room in data)) * 1.8)
        cursor_x = 0.0
        cursor_z = 0.0
        row_depth = 0.0
        for room in sorted(data, key=lambda item: item["room_id"]):
            if cursor_x > 0 and cursor_x + room["width"] > max_row_width:
                cursor_x = 0.0
                cursor_z += row_depth + ROOM_GAP
                row_depth = 0.0
            room["x"] = cursor_x + room["width"] / 2
            room["z"] = cursor_z + room["depth"] / 2
            cursor_x += room["width"] + ROOM_GAP
            row_depth = max(row_depth, room["depth"])
        new_center_x = sum(room["x"] for room in data) / len(data)
        new_center_z = sum(room["z"] for room in data) / len(data)
        for room in data:
            room["x"] += old_center_x - new_center_x
            room["z"] += old_center_z - new_center_z
            update_room_layout(room["room_id"], room["x"], room["z"], room["width"], room["depth"])

    pack_rooms_without_overlap()

    min_x = min(item["x"] - item["width"] / 2 for item in data)
    max_x = max(item["x"] + item["width"] / 2 for item in data)
    min_z = min(item["z"] - item["depth"] / 2 for item in data)
    max_z = max(item["z"] + item["depth"] / 2 for item in data)
    scene_width = max(7.0, max_x - min_x + 3.0)
    scene_depth = max(7.0, max_z - min_z + 3.0)
    center_x = (min_x + max_x) / 2
    center_z = (min_z + max_z) / 2
    scene_frame = {
        "center_x": center_x,
        "center_z": center_z,
        "width": scene_width,
        "depth": scene_depth,
    }
    scene_bounds = {
        "min_x": center_x - scene_width / 2 + ROOM_BOUNDARY_PADDING,
        "max_x": center_x + scene_width / 2 - ROOM_BOUNDARY_PADDING,
        "min_z": center_z - scene_depth / 2 + ROOM_BOUNDARY_PADDING,
        "max_z": center_z + scene_depth / 2 - ROOM_BOUNDARY_PADDING,
    }
    bars = []
    camera_state = {
        "mode": "walk",
        "angle": 0.0,
        "distance": max(12.0, max(scene_width, scene_depth) * 1.4),
        "height": max(7.0, max(scene_width, scene_depth) * 0.55),
        "walk_x": center_x,
        "walk_z": scene_bounds["min_z"] + 0.5,
        "heading": 0.0,
    }
    selected = {"kind": "room", "view": None}
    device_hold = {"view": None, "elapsed": 0.0, "dragging": False}
    room_views = []
    appliance_views = []

    Entity(
        parent=camera.ui,
        model="quad",
        position=(-0.45, 0.405, 0.08),
        scale=(0.78, 0.16),
        color=color.rgba32(18, 25, 35, 205),
    )
    Entity(
        parent=camera.ui,
        model="quad",
        position=(0.62, 0.34, 0.08),
        scale=(0.40, 0.28),
        color=color.rgba32(18, 25, 35, 215),
    )

    base = Entity(
        model="cube",
        position=(center_x, -0.16, center_z),
        scale=(scene_width, 0.08, scene_depth),
        color=color.rgb32(74, 89, 106),
        parent=scene,
    )

    def aim_edit_camera() -> None:
        camera.orthographic = True
        camera.fov = max(scene_frame["width"], scene_frame["depth"]) * 1.25
        camera.position = (
            scene_frame["center_x"],
            max(12.0, max(scene_frame["width"], scene_frame["depth"]) * 1.25),
            scene_frame["center_z"],
        )
        camera.look_at((scene_frame["center_x"], 0.7, scene_frame["center_z"]))

    def aim_walk_camera() -> None:
        camera.orthographic = False
        camera.fov = 60
        camera.position = (
            camera_state["walk_x"],
            WALK_EYE_HEIGHT,
            camera_state["walk_z"],
        )
        camera.rotation = (0, camera_state["heading"], 0)

    def aim_camera() -> None:
        if camera_state["mode"] == "edit":
            aim_edit_camera()
        else:
            aim_walk_camera()

    aim_camera()

    def blend_rgb(start: tuple[int, int, int], end: tuple[int, int, int], amount: float):
        amount = max(0.0, min(1.0, amount))
        return tuple(round(start[index] + (end[index] - start[index]) * amount) for index in range(3))

    def heat_color(amount: float):
        if amount < 0.5:
            rgb = blend_rgb((61, 153, 91), (232, 170, 58), amount / 0.5)
        else:
            rgb = blend_rgb((232, 170, 58), (210, 73, 66), (amount - 0.5) / 0.5)
        return color.rgb32(*rgb)

    def brighten(rgb_color, value: int = 28):
        red, green, blue = rgb_color.rgb32
        return color.rgb32(
            min(255, red + value),
            min(255, green + value),
            min(255, blue + value),
        )

    def select_room(item: dict) -> None:
        appliance_lines = item["appliances"] or ["Sem eletrodomesticos cadastrados."]
        selected["kind"] = "room"
        selected["view"] = item
        detail.text = (
            f"{item['room_name']}\n"
            f"Total: {item['monthly_kwh']:.1f} kWh/mes\n"
            f"Nivel: {consumption_color_name(item['monthly_kwh'])}\n"
            f"Pos: X {item['x']:.2f}, Z {item['z']:.2f}\n"
            f"Tamanho: {item['width']:.2f} x {item['depth']:.2f}\n\n"
            + "\n".join(appliance_lines[:8])
        )

    def select_appliance(appliance: dict, room: dict) -> None:
        selected["kind"] = "appliance"
        selected["view"] = appliance
        detail.text = (
            f"{appliance['name']}\n"
            f"Comodo: {room['room_name']}\n"
            f"Consumo: {appliance['monthly_kwh']:.1f} kWh/mes\n"
            f"Potencia: {appliance['power_watts']:.0f} W\n"
            f"Horas/dia: {appliance['hours_per_day']:.1f}\n"
            f"Pos: X {appliance['x']:.2f}, Z {appliance['z']:.2f}\n"
            f"Tamanho: {appliance['size']:.2f}"
        )

    def refresh_selected_detail() -> None:
        if selected["kind"] == "room" and selected["view"]:
            select_room(selected["view"])
        elif selected["kind"] == "appliance" and selected["view"]:
            appliance = selected["view"]
            room = next(
                (item for item in data if item["room_id"] == appliance["room_id"]),
                None,
            )
            if room:
                select_appliance(appliance, room)

    def clamp_value(value: float, minimum: float, maximum: float) -> float:
        return max(minimum, min(maximum, value))

    def room_edges(room: dict) -> tuple[float, float, float, float]:
        return (
            room["x"] - room["width"] / 2,
            room["x"] + room["width"] / 2,
            room["z"] - room["depth"] / 2,
            room["z"] + room["depth"] / 2,
        )

    def room_overlaps_other(room: dict) -> bool:
        return room_overlap_area(room) > 0.001

    def room_overlap_area(room: dict) -> float:
        left, right, back, front = room_edges(room)
        padding = ROOM_GAP
        total = 0.0
        for other in data:
            if other["room_id"] == room["room_id"]:
                continue
            other_left, other_right, other_back, other_front = room_edges(other)
            overlap_width = min(right, other_right + padding) - max(left, other_left - padding)
            overlap_depth = min(front, other_front + padding) - max(back, other_back - padding)
            if overlap_width > 0 and overlap_depth > 0:
                total += overlap_width * overlap_depth
        return total

    def update_base_from_rooms() -> None:
        min_room_x = min(room["x"] - room["width"] / 2 for room in data)
        max_room_x = max(room["x"] + room["width"] / 2 for room in data)
        min_room_z = min(room["z"] - room["depth"] / 2 for room in data)
        max_room_z = max(room["z"] + room["depth"] / 2 for room in data)
        scene_frame["width"] = max(7.0, max_room_x - min_room_x + 3.0)
        scene_frame["depth"] = max(7.0, max_room_z - min_room_z + 3.0)
        scene_frame["center_x"] = (min_room_x + max_room_x) / 2
        scene_frame["center_z"] = (min_room_z + max_room_z) / 2
        base.position = (scene_frame["center_x"], -0.16, scene_frame["center_z"])
        base.scale = (scene_frame["width"], 0.08, scene_frame["depth"])
        scene_bounds["min_x"] = (
            scene_frame["center_x"] - scene_frame["width"] / 2 + ROOM_BOUNDARY_PADDING
        )
        scene_bounds["max_x"] = (
            scene_frame["center_x"] + scene_frame["width"] / 2 - ROOM_BOUNDARY_PADDING
        )
        scene_bounds["min_z"] = (
            scene_frame["center_z"] - scene_frame["depth"] / 2 + ROOM_BOUNDARY_PADDING
        )
        scene_bounds["max_z"] = (
            scene_frame["center_z"] + scene_frame["depth"] / 2 - ROOM_BOUNDARY_PADDING
        )
        camera_state["distance"] = max(
            camera_state["distance"],
            max(scene_frame["width"], scene_frame["depth"]) * 1.15,
        )
        camera_state["walk_x"] = clamp_value(
            camera_state["walk_x"], scene_bounds["min_x"], scene_bounds["max_x"]
        )
        camera_state["walk_z"] = clamp_value(
            camera_state["walk_z"], scene_bounds["min_z"], scene_bounds["max_z"]
        )

    def clamp_room_center_to_scene(room: dict) -> None:
        half_width = room["width"] / 2
        half_depth = room["depth"] / 2
        room["x"] = clamp_value(
            room["x"],
            scene_bounds["min_x"] + half_width,
            scene_bounds["max_x"] - half_width,
        )
        room["z"] = clamp_value(
            room["z"],
            scene_bounds["min_z"] + half_depth,
            scene_bounds["max_z"] - half_depth,
        )

    def capture_room_state(room: dict) -> tuple[float, float, float, float]:
        return (room["x"], room["z"], room["width"], room["depth"])

    def restore_room_state(room: dict, state: tuple[float, float, float, float]) -> None:
        room["x"], room["z"], room["width"], room["depth"] = state

    def clamp_appliance_to_room(appliance: dict, room: dict) -> None:
        half_size = appliance["size"] / 2
        max_x_offset = max(0.0, room["width"] / 2 - half_size)
        max_z_offset = max(0.0, room["depth"] / 2 - half_size)
        appliance["x"] = clamp_value(appliance["x"], -max_x_offset, max_x_offset)
        appliance["z"] = clamp_value(appliance["z"], -max_z_offset, max_z_offset)

    def save_room_view(view: dict) -> None:
        room = view["data"]
        view["resize_anchor"] = None
        view["last_good"] = capture_room_state(room)
        view["last_overlap"] = room_overlap_area(room)
        update_room_layout(room["room_id"], room["x"], room["z"], room["width"], room["depth"])
        for appliance_view in view["appliance_views"]:
            appliance = appliance_view["data"]
            update_appliance_layout(
                appliance["id"], appliance["x"], appliance["z"], appliance["size"]
            )

    def save_appliance_view(view: dict) -> None:
        appliance = view["data"]
        update_appliance_layout(appliance["id"], appliance["x"], appliance["z"], appliance["size"])

    def sync_appliance_view(view: dict) -> None:
        room = view["room"]
        appliance = view["data"]
        clamp_appliance_to_room(appliance, room)
        world_x = room["x"] + appliance["x"]
        world_z = room["z"] + appliance["z"]
        size = appliance["size"]
        entity = view["entity"]
        entity.min_x = room["x"] - room["width"] / 2 + size / 2
        entity.max_x = room["x"] + room["width"] / 2 - size / 2
        entity.min_z = room["z"] - room["depth"] / 2 + size / 2
        entity.max_z = room["z"] + room["depth"] / 2 - size / 2
        entity.position = (world_x, 0.20, world_z)
        entity.scale = (size, 0.38, size)
        view["handle"].position = (world_x + size / 2, 0.48, world_z + size / 2)
        view["label"].position = (world_x, 0.68, world_z)

    def sync_room_view(view: dict) -> None:
        room = view["data"]
        floor = view["floor"]
        floor.position = (room["x"], -0.05, room["z"])
        floor.scale = (room["width"], 0.1, room["depth"])
        view["handle"].position = (
            room["x"] + room["width"] / 2,
            0.16,
            room["z"] + room["depth"] / 2,
        )
        view["room_label"].position = (room["x"], 0.12, room["z"])
        view["room_label"].scale = max(
            0.75, min(1.2, min(room["width"], room["depth"]) * 0.25)
        )
        view["top_label"].position = (room["x"], view["height"] + 0.45, room["z"])
        view["kwh_label"].position = (room["x"], view["height"] + 0.12, room["z"])
        for bar in view["bars"]:
            bar.x = room["x"]
            bar.z = room["z"]
            bar.scale_x = min(0.95, max(0.45, room["width"] * 0.24))
            bar.scale_z = bar.scale_x
        for appliance_view in view["appliance_views"]:
            sync_appliance_view(appliance_view)
        update_base_from_rooms()

    def set_room_chart_collapsed(view: dict, collapsed: bool) -> None:
        for index, bar in enumerate(view["bars"]):
            bar.enabled = not collapsed or index == 0
        view["top_label"].enabled = not collapsed
        view["kwh_label"].enabled = not collapsed

    def restore_all_charts() -> None:
        for room_view in room_views:
            set_room_chart_collapsed(room_view, False)

    def move_room_from_floor(view: dict) -> None:
        room = view["data"]
        floor = view["floor"]
        room["x"] = floor.x
        room["z"] = floor.z
        if room_overlaps_other(room):
            restore_room_state(room, view["last_good"])
        else:
            view["last_good"] = capture_room_state(room)
            view["last_overlap"] = 0.0
        sync_room_view(view)
        refresh_selected_detail()

    def resize_room_from_handle(view: dict) -> None:
        room = view["data"]
        handle = view["handle"]
        if view["resize_anchor"] is None:
            view["resize_anchor"] = (
                room["x"] - room["width"] / 2,
                room["z"] - room["depth"] / 2,
            )
        opposite_x, opposite_z = view["resize_anchor"]
        width = max(MIN_ROOM_SIZE, handle.x - opposite_x)
        depth = max(MIN_ROOM_SIZE, handle.z - opposite_z)
        room["x"] = opposite_x + width / 2
        room["z"] = opposite_z + depth / 2
        room["width"] = width
        room["depth"] = depth
        if room_overlaps_other(room):
            restore_room_state(room, view["last_good"])
        else:
            view["last_good"] = capture_room_state(room)
            view["last_overlap"] = 0.0
        sync_room_view(view)
        refresh_selected_detail()

    def move_appliance_from_entity(view: dict) -> None:
        appliance = view["data"]
        room = view["room"]
        entity = view["entity"]
        appliance["x"] = entity.x - room["x"]
        appliance["z"] = entity.z - room["z"]
        clamp_appliance_to_room(appliance, room)
        sync_appliance_view(view)
        refresh_selected_detail()

    def resize_appliance_from_handle(view: dict) -> None:
        appliance = view["data"]
        room = view["room"]
        handle = view["handle"]
        entity = view["entity"]
        max_room_size = max(
            MIN_APPLIANCE_SIZE,
            min(MAX_APPLIANCE_SIZE, room["width"] - 0.08, room["depth"] - 0.08),
        )
        raw_size = max(abs(handle.x - entity.x), abs(handle.z - entity.z)) * 2
        appliance["size"] = clamp_value(raw_size, MIN_APPLIANCE_SIZE, max_room_size)
        clamp_appliance_to_room(appliance, room)
        sync_appliance_view(view)
        refresh_selected_detail()

    def make_appliance_view(appliance: dict, room: dict) -> dict:
        world_x = room["x"] + appliance["x"]
        world_z = room["z"] + appliance["z"]
        usage_ratio = 0 if max_kwh == 0 else appliance["monthly_kwh"] / max_kwh
        device_color = heat_color(usage_ratio)
        entity = Draggable(
            model="cube",
            position=(world_x, 0.20, world_z),
            scale=(appliance["size"], 0.38, appliance["size"]),
            color=device_color,
            collider="box",
            parent=scene,
            plane_direction=(0, 1, 0),
            lock=(0, 1, 0),
            step=(0.05, 0, 0.05),
        )
        entity.default_color = device_color
        entity.hover_color = brighten(device_color, 38)
        entity.edit_type = "appliance"
        entity.appliance_data = appliance
        entity.room_data = room
        entity.input = lambda _key: None
        handle = Draggable(
            model="cube",
            position=(world_x + appliance["size"] / 2, 0.48, world_z + appliance["size"] / 2),
            scale=(0.18, 0.18, 0.18),
            color=color.rgb32(245, 247, 250),
            collider="box",
            parent=scene,
            plane_direction=(0, 1, 0),
            lock=(0, 1, 0),
            step=(0.05, 0, 0.05),
        )
        handle.default_color = color.rgb32(245, 247, 250)
        handle.hover_color = color.rgb32(105, 195, 255)
        handle.edit_type = "appliance_size"
        handle.appliance_data = appliance
        handle.room_data = room
        label = Text(
            text=appliance["name"],
            position=(world_x, 0.68, world_z),
            origin=(0, 0),
            scale=0.42,
            color=color.rgb32(245, 247, 250),
            billboard=True,
            parent=scene,
        )
        view = {
            "data": appliance,
            "room": room,
            "entity": entity,
            "handle": handle,
            "label": label,
        }
        entity.appliance_view = view
        handle.appliance_view = view
        entity.drop = lambda view=view: save_appliance_view(view)
        handle.drop = lambda view=view: save_appliance_view(view)
        appliance_views.append(view)
        return view

    for index, item in enumerate(data):
        x = item["x"]
        z = item["z"]
        room_width = item["width"]
        room_depth = item["depth"]
        target_height = float(normalized[index])

        floor = Draggable(
            model="cube",
            position=(x, -0.05, z),
            scale=(room_width, 0.1, room_depth),
            color=color.rgb32(196, 210, 226),
            collider="box",
            parent=scene,
            plane_direction=(0, 1, 0),
            lock=(0, 1, 0),
            step=(0.05, 0, 0.05),
        )
        floor.room_data = item
        floor.edit_type = "room"
        floor.default_color = color.rgb32(196, 210, 226)
        floor.hover_color = color.rgb32(219, 231, 245)

        bar_width = min(0.95, max(0.45, room_width * 0.24))
        segment_count = 9
        segment_gap = 0.035
        segment_height = max(0.08, (target_height - segment_gap * (segment_count - 1)) / segment_count)
        usage_ratio = 0 if max_kwh == 0 else item["monthly_kwh"] / max_kwh
        room_bars = []
        for segment in range(segment_count):
            segment_ratio = segment / max(1, segment_count - 1)
            heat = min(1.0, usage_ratio * 0.65 + segment_ratio * 0.35)
            segment_color = heat_color(heat)
            segment_y = (segment + 0.5) * (segment_height + segment_gap)
            bar = Entity(
                model="cube",
                position=(x, 0.05, z),
                scale=(bar_width, 0.05, bar_width),
                color=segment_color,
                collider="box",
                parent=scene,
            )
            bar.target_height = segment_height
            bar.target_y = segment_y
            bar.default_color = segment_color
            bar.hover_color = brighten(segment_color)
            bar.pressed_color = color.rgb32(255, 255, 255)
            bar.room_data = item
            bars.append(bar)
            room_bars.append(bar)

        room_label = Text(
            text=item["room_name"],
            position=(x, 0.12, z),
            rotation=(90, 0, 0),
            origin=(0, 0),
            scale=max(0.75, min(1.2, min(room_width, room_depth) * 0.25)),
            color=color.rgb32(22, 32, 44),
            always_on_top=True,
            render_queue=1,
            parent=scene,
        )
        top_label = Text(
            text=item["top_appliance"],
            position=(x, target_height + 0.45, z),
            origin=(0, 0),
            scale=0.72,
            color=color.rgb32(255, 255, 255),
            billboard=True,
            parent=scene,
        )
        kwh_label = Text(
            text=f"{item['monthly_kwh']:.1f} kWh",
            position=(x, target_height + 0.12, z),
            origin=(0, 0),
            scale=0.62,
            color=color.rgb32(226, 235, 246),
            billboard=True,
            parent=scene,
        )
        room_handle = Draggable(
            model="cube",
            position=(x + room_width / 2, 0.16, z + room_depth / 2),
            scale=(0.24, 0.24, 0.24),
            color=color.rgb32(39, 136, 207),
            collider="box",
            parent=scene,
            plane_direction=(0, 1, 0),
            lock=(0, 1, 0),
            step=(0.05, 0, 0.05),
        )
        room_handle.default_color = color.rgb32(39, 136, 207)
        room_handle.hover_color = color.rgb32(112, 199, 255)
        room_handle.edit_type = "room_size"
        room_handle.room_data = item
        view = {
            "data": item,
            "floor": floor,
            "handle": room_handle,
            "room_label": room_label,
            "top_label": top_label,
            "kwh_label": kwh_label,
            "bars": room_bars,
            "height": target_height,
            "appliance_views": [],
            "last_good": capture_room_state(item),
            "last_overlap": room_overlap_area(item),
            "resize_anchor": None,
        }
        floor.drop = lambda view=view: save_room_view(view)
        room_handle.drop = lambda view=view: save_room_view(view)
        view["appliance_views"] = [
            make_appliance_view(appliance, item) for appliance in item["appliance_items"]
        ]
        room_views.append(view)

    def animate_bars() -> None:
        for index, bar in enumerate(bars):
            bar.scale_y = 0.05
            bar.y = 0.05
            delay = index * 0.018
            invoke(
                bar.animate_scale_y,
                bar.target_height,
                duration=0.75,
                curve=curve.out_expo,
                delay=delay,
            )
            invoke(
                bar.animate_y,
                bar.target_y,
                duration=0.75,
                curve=curve.out_expo,
                delay=delay,
            )

    def refresh_energy_visuals() -> None:
        current_max = max((room["monthly_kwh"] for room in data), default=1) or 1
        for view in room_views:
            room = view["data"]
            target_height = float(
                np.interp([room["monthly_kwh"]], [0, current_max], [0.35, 5.5])[0]
            )
            view["height"] = target_height
            segment_count = max(1, len(view["bars"]))
            segment_gap = 0.035
            segment_height = max(
                0.08, (target_height - segment_gap * (segment_count - 1)) / segment_count
            )
            for segment, bar in enumerate(view["bars"]):
                bar.target_height = segment_height
                bar.target_y = (segment + 0.5) * (segment_height + segment_gap)
                bar.scale_y = segment_height
                bar.y = bar.target_y
            room["appliances"] = [
                f"{item['data']['name']}: {item['data']['monthly_kwh']:.1f} kWh/mes"
                for item in view["appliance_views"]
            ]
            view["kwh_label"].text = f"{room['monthly_kwh']:.1f} kWh"
            sync_room_view(view)

    def adjust_selected_appliance_usage(power_delta: float = 0.0, hours_delta: float = 0.0) -> None:
        if selected["kind"] != "appliance" or not selected["view"]:
            return
        appliance = selected["view"]
        room = next((item for item in data if item["room_id"] == appliance["room_id"]), None)
        if not room:
            return
        old_kwh = appliance["monthly_kwh"]
        appliance["power_watts"] = max(1.0, appliance["power_watts"] + power_delta)
        appliance["hours_per_day"] = clamp_value(
            appliance["hours_per_day"] + hours_delta, 0.0, 24.0
        )
        appliance["monthly_kwh"] = monthly_kwh(
            appliance["power_watts"], appliance["hours_per_day"]
        )
        room["monthly_kwh"] = max(0.0, room["monthly_kwh"] + appliance["monthly_kwh"] - old_kwh)
        update_appliance_usage(
            appliance["id"], appliance["power_watts"], appliance["hours_per_day"]
        )
        refresh_energy_visuals()
        select_appliance(appliance, room)

    def start_device_hold(view: dict) -> None:
        device_hold["view"] = view
        device_hold["elapsed"] = 0.0
        device_hold["dragging"] = False
        select_appliance(view["data"], view["room"])

    def start_device_drag() -> None:
        view = device_hold["view"]
        if not view or device_hold["dragging"]:
            return
        restore_all_charts()
        room_view = next(
            (item for item in room_views if item["data"]["room_id"] == view["room"]["room_id"]),
            None,
        )
        if room_view:
            set_room_chart_collapsed(room_view, True)
        view["entity"].start_dragging()
        device_hold["dragging"] = True

    def finish_device_hold() -> None:
        view = device_hold["view"]
        if view and device_hold["dragging"]:
            view["entity"].stop_dragging()
            move_appliance_from_entity(view)
            save_appliance_view(view)
        restore_all_charts()
        device_hold["view"] = None
        device_hold["elapsed"] = 0.0
        device_hold["dragging"] = False

    def any_dragging() -> bool:
        for view in room_views:
            if view["floor"].dragging or view["handle"].dragging:
                return True
        if device_hold["dragging"]:
            return True
        return any(
            view["handle"].dragging for view in appliance_views
        )

    def set_edit_enabled(enabled: bool) -> None:
        camera_state["mode"] = "edit" if enabled else "walk"
        info.text = (
            "Modo edicao: arraste pisos/suportes; segure aparelho por 1s para mover; I/K watts, U/J horas; Tab volta."
            if enabled
            else "Modo passeio: W/A/S/D andam, setas giram, Tab entra na edicao."
        )
        for bar in bars:
            bar.collision = False
        for view in room_views:
            view["floor"].collision = enabled
            view["handle"].enabled = enabled
            view["handle"].collision = enabled
        for view in appliance_views:
            view["entity"].collision = enabled
            view["handle"].enabled = enabled
            view["handle"].collision = enabled
        if not enabled:
            finish_device_hold()
        aim_camera()

    def input(key: str) -> None:
        if key == "left mouse up" and device_hold["view"]:
            finish_device_hold()
        elif key == "tab" and not any_dragging():
            set_edit_enabled(camera_state["mode"] != "edit")
        elif camera_state["mode"] == "walk":
            if key == "escape":
                application.quit()
        elif key == "r":
            animate_bars()
        elif key == "scroll up":
            camera_state["distance"] = max(6.0, camera_state["distance"] - 1.0)
            aim_camera()
        elif key == "scroll down":
            camera_state["distance"] = min(40.0, camera_state["distance"] + 1.0)
            aim_camera()
        elif key == "i":
            adjust_selected_appliance_usage(power_delta=10.0)
        elif key == "k":
            adjust_selected_appliance_usage(power_delta=-10.0)
        elif key == "u":
            adjust_selected_appliance_usage(hours_delta=0.5)
        elif key == "j":
            adjust_selected_appliance_usage(hours_delta=-0.5)
        elif key == "left mouse down" and mouse.hovered_entity:
            selected_room = getattr(mouse.hovered_entity, "room_data", None)
            selected_appliance = getattr(mouse.hovered_entity, "appliance_data", None)
            edit_type = getattr(mouse.hovered_entity, "edit_type", "")
            if edit_type == "appliance" and selected_appliance and selected_room:
                view = getattr(mouse.hovered_entity, "appliance_view", None)
                if view:
                    start_device_hold(view)
            elif edit_type.startswith("appliance") and selected_appliance and selected_room:
                select_appliance(selected_appliance, selected_room)
            elif selected_room:
                mouse.hovered_entity.color = getattr(
                    mouse.hovered_entity, "pressed_color", mouse.hovered_entity.color
                )
                select_room(selected_room)
        elif key == "escape":
            application.quit()

    def update() -> None:
        dragging = any_dragging()
        if camera_state["mode"] == "walk":
            turn = held_keys["right arrow"] - held_keys["left arrow"]
            if turn:
                camera_state["heading"] += turn * WALK_TURN_SPEED * time.dt
            forward = held_keys["w"] - held_keys["s"]
            strafe = held_keys["d"] - held_keys["a"]
            if forward or strafe or turn:
                heading = math.radians(camera_state["heading"])
                next_x = camera_state["walk_x"]
                next_z = camera_state["walk_z"]
                next_x += math.sin(heading) * forward * WALK_SPEED * time.dt
                next_z += math.cos(heading) * forward * WALK_SPEED * time.dt
                next_x += math.cos(heading) * strafe * WALK_SPEED * time.dt
                next_z -= math.sin(heading) * strafe * WALK_SPEED * time.dt
                camera_state["walk_x"] = clamp_value(
                    next_x, scene_bounds["min_x"], scene_bounds["max_x"]
                )
                camera_state["walk_z"] = clamp_value(
                    next_z, scene_bounds["min_z"], scene_bounds["max_z"]
                )
                aim_camera()
            return

        if device_hold["view"] and mouse.left:
            device_hold["elapsed"] += time.dt
            if device_hold["elapsed"] >= DEVICE_HOLD_SECONDS:
                start_device_drag()
        elif device_hold["view"]:
            finish_device_hold()

        if not dragging:
            turn = held_keys["right arrow"] - held_keys["left arrow"]
            turn += held_keys["d"] - held_keys["a"]
            lift = held_keys["w"] - held_keys["s"]
            if turn:
                camera_state["angle"] += turn * 65 * time.dt
            if lift:
                camera_state["height"] = min(
                    22.0, max(3.0, camera_state["height"] + lift * 7 * time.dt)
                )
            if turn or lift:
                aim_camera()

        for view in room_views:
            if view["floor"].dragging:
                move_room_from_floor(view)
            if view["handle"].dragging:
                resize_room_from_handle(view)
        for view in appliance_views:
            if view["entity"].dragging:
                move_appliance_from_entity(view)
            if view["handle"].dragging:
                resize_appliance_from_handle(view)

        hovered = mouse.hovered_entity
        for bar in bars:
            bar.color = bar.hover_color if hovered == bar else bar.default_color
        for view in room_views:
            floor = view["floor"]
            handle = view["handle"]
            floor.color = floor.hover_color if hovered == floor else floor.default_color
            handle.color = handle.hover_color if hovered == handle else handle.default_color
        for view in appliance_views:
            entity = view["entity"]
            handle = view["handle"]
            entity.color = entity.hover_color if hovered == entity else entity.default_color
            handle.color = handle.hover_color if hovered == handle else handle.default_color

    __main__.input = input
    __main__.update = update
    set_edit_enabled(False)
    animate_bars()
    select_room(data[0])
    app.run()
