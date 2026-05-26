from __future__ import annotations

import __main__
import atexit
import math
from pathlib import Path

from config import (
    LOW_LIMIT_KWH,
    MAX_APPLIANCE_HEIGHT,
    MAX_APPLIANCE_SIZE,
    MEDIUM_LIMIT_KWH,
    MIN_APPLIANCE_SIZE,
    MIN_ROOM_SIZE,
    DEFAULT_MAIN_FLOOR_TEXTURE,
    DEFAULT_LIGHT_ENABLED,
    DEFAULT_LIGHT_X,
    DEFAULT_LIGHT_Y,
    DEFAULT_LIGHT_Z,
    DEFAULT_ROOM_COLOR,
    DEFAULT_ROOM_TEXTURE,
    DEFAULT_TEXTURE_MODE,
    DEFAULT_SKY_COLOR,
    ROOM_GAP,
    ROOM_BOUNDARY_PADDING,
    SKY_COLOR_PRESETS,
    TEXTURE_PRESETS,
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
    fetch_scene_settings,
    monthly_kwh,
    update_room_color,
    update_room_texture,
    update_room_texture_mode,
    update_appliance_layout,
    update_appliance_style,
    update_appliance_usage,
    update_room_layout,
    update_scene_setting,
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
            "color": room_layouts[item["room_id"]].get("color", DEFAULT_ROOM_COLOR),
            "floor_texture": room_layouts[item["room_id"]].get(
                "floor_texture", DEFAULT_ROOM_TEXTURE
            ),
            "floor_texture_mode": room_layouts[item["room_id"]].get(
                "floor_texture_mode", DEFAULT_TEXTURE_MODE
            ),
        }
        for item in totals
    ]


def run_3d_view() -> None:
    try:
        import ursina as ursina_module
        import numpy as np
        from ursina import (
            AmbientLight,
            DirectionalLight,
            Draggable,
            Entity,
            Text,
            Ursina,
            Vec3,
            application,
            camera,
            color,
            curve,
            held_keys,
            invoke,
            load_texture,
            mouse,
            scene,
            time,
            window,
        )
        from ursina.shaders import lit_with_shadows_shader
    except ImportError as exc:
        missing = str(exc).split("'")[-2] if "'" in str(exc) else "ursina/numpy"
        print(
            f"Dependência ausente: {missing}. Instale com: python -m pip install -r requirements.txt"
        )
        return

    data = build_visualization_data()
    scene_settings = fetch_scene_settings()
    window.make_editor_gui = lambda: None
    app = Ursina(
        title="Lumilar 3D",
        borderless=False,
        fullscreen=False,
        development_mode=False,
        editor_ui_enabled=False,
        show_ursina_splash=False,
    )
    window.editor_ui = Entity(parent=camera.ui, enabled=False, eternal=True)

    def parse_hex_color(value: str, fallback: str) -> tuple[int, int, int]:
        value = value if value and value.startswith("#") and len(value) == 7 else fallback
        return (int(value[1:3], 16), int(value[3:5], 16), int(value[5:7], 16))

    window.color = color.rgb32(
        *parse_hex_color(scene_settings.get("sky_color", DEFAULT_SKY_COLOR), DEFAULT_SKY_COLOR)
    )
    camera.fov = 60

    ambient_light = AmbientLight(color=color.rgba32(92, 98, 108, 255))
    sun = DirectionalLight(shadow_map_resolution=(2048, 2048), shadows=True)
    PointLight = getattr(ursina_module, "PointLight", DirectionalLight)
    source_light = PointLight()
    source_light.parent = scene
    source_light.color = color.rgba32(255, 244, 216, 255)
    ambient_with_shadows = color.rgba32(92, 98, 108, 255)
    ambient_without_shadows = color.rgba32(205, 205, 198, 255)
    direct_light_color = color.rgba32(255, 244, 216, 255)
    disabled_light_color = color.rgba32(0, 0, 0, 0)
    shadow_shader = lit_with_shadows_shader

    hud_left_bg = Entity(
        parent=camera.ui,
        model="quad",
        position=(-0.555, 0.415, 0.09),
        scale=(0.62, 0.15),
        color=color.rgba32(13, 19, 28, 218),
    )
    hud_right_bg = Entity(
        parent=camera.ui,
        model="quad",
        position=(0.595, 0.325, 0.09),
        scale=(0.46, 0.32),
        color=color.rgba32(13, 19, 28, 226),
    )
    hud_left_accent = Entity(
        parent=camera.ui,
        model="quad",
        position=(-0.84, 0.415, 0.08),
        scale=(0.010, 0.10),
        color=color.rgb32(105, 195, 255),
    )
    hud_right_accent = Entity(
        parent=camera.ui,
        model="quad",
        position=(0.385, 0.325, 0.08),
        scale=(0.010, 0.20),
        color=color.rgb32(105, 195, 255),
    )
    title = Text(
        text="Lumilar",
        position=(-0.84, 0.465, -0.02),
        scale=1.06,
        color=color.rgb32(245, 247, 250),
    )
    info = Text(
        text="Modo passeio: mouse olha, W/A/S/D andam, E inspeciona aparelho, Tab edita.",
        position=(-0.84, 0.405, -0.02),
        scale=0.68,
        color=color.rgb32(216, 225, 236),
    )
    detail = Text(
        text="",
        position=(0.385, 0.445, -0.02),
        scale=0.62,
        color=color.rgb32(245, 247, 250),
    )
    inspect_prompt_bg = Entity(
        parent=camera.ui,
        model="quad",
        position=(0, -0.405, 0.07),
        scale=(0.42, 0.072),
        color=color.rgba32(13, 19, 28, 225),
        enabled=False,
    )
    inspect_prompt_text = Text(
        parent=camera.ui,
        text="E  Inspecionar aparelho",
        position=(-0.175, -0.421, -0.02),
        scale=0.72,
        color=color.rgb32(245, 247, 250),
        enabled=False,
    )
    device_info_panel = Entity(
        parent=camera.ui,
        model="quad",
        position=(0, 0.02, 0.05),
        scale=(0.68, 0.46),
        color=color.rgba32(10, 16, 24, 242),
        enabled=False,
    )
    device_info_accent = Entity(
        parent=camera.ui,
        model="quad",
        position=(-0.332, 0.01, 0.05),
        scale=(0.012, 0.40),
        color=color.rgb32(105, 195, 255),
        enabled=False,
    )
    device_info_title = Text(
        parent=camera.ui,
        text="",
        position=(-0.285, 0.185, -0.02),
        scale=1.0,
        color=color.rgb32(255, 255, 255),
        enabled=False,
    )
    device_info_text = Text(
        parent=camera.ui,
        text="",
        position=(-0.285, 0.105, -0.02),
        scale=0.72,
        color=color.rgb32(220, 231, 242),
        enabled=False,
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
    all_appliance_items = [
        appliance
        for room in data
        for appliance in room["appliance_items"]
    ]
    max_device_kwh = max(
        (appliance["monthly_kwh"] for appliance in all_appliance_items),
        default=1,
    ) or 1
    normalized = np.interp(
        [item["monthly_kwh"] for item in data],
        [0, max_kwh],
        [0.35, 5.5],
    )
    room_color_palette = (
        DEFAULT_ROOM_COLOR,
        "#b8d6c0",
        "#d8c9a5",
        "#d6b7bd",
        "#b9c6e3",
        "#c9bddb",
        "#b7d9dc",
    )
    appliance_color_palette = (
        "",
        "#69c3ff",
        "#8bd17c",
        "#e8aa3a",
        "#d24942",
        "#f5f7fa",
        "#a98bd1",
    )
    texture_palette = TEXTURE_PRESETS
    sky_color_palette = SKY_COLOR_PRESETS
    walk_mouse_sensitivity = 70.0
    failed_textures = set()

    def hex_to_rgb(value: str) -> tuple[int, int, int]:
        return parse_hex_color(value, DEFAULT_ROOM_COLOR)

    def appliance_rgb(appliance: dict, fallback):
        value = appliance.get("color", "")
        if value and value.startswith("#") and len(value) == 7:
            return color.rgb32(*parse_hex_color(value, DEFAULT_ROOM_COLOR))
        return fallback

    def resolve_texture(value: str):
        value = (value or "").strip()
        if not value:
            return None
        path = Path(value).expanduser()
        if path.is_file():
            try:
                return load_texture(path.name, folder=path.parent, use_cache=False)
            except Exception:
                return None
        try:
            return load_texture(value)
        except Exception:
            return None

    def set_entity_texture(entity, value: str) -> None:
        value = (value or "").strip()
        current_scale = tuple(entity.texture_scale)
        if value in failed_textures:
            entity.texture = None
            return
        texture = resolve_texture(value)
        if value and texture is None:
            failed_textures.add(value)
            entity.texture = None
            return
        try:
            entity.texture = texture
            if texture is not None:
                entity.texture_scale = current_scale
        except Exception:
            if value:
                failed_textures.add(value)
            entity.texture = None

    def enable_scene_lighting(entity) -> None:
        entity.shader = shadow_shader
        entity.set_shader_input("shadow_color", color.rgba32(24, 28, 34, 115))

    def texture_scale_for_mode(
        texture_mode: str, repeat_scale: tuple[float, float]
    ) -> tuple[float, float]:
        if texture_mode == "stretch":
            return (1, 1)
        return repeat_scale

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
        "edit_x": center_x,
        "edit_z": center_z,
        "walk_x": center_x,
        "walk_z": scene_bounds["min_z"] + 0.5,
        "heading": 0.0,
        "pitch": 0.0,
        "charts_visible": True,
        "light_key_down": False,
    }
    selected = {"kind": "room", "view": None}
    walk_focus = {"room_id": None}
    save_state = {"exiting": False}
    room_views = []
    appliance_views = []

    base = Entity(
        model="cube",
        position=(center_x, -0.16, center_z),
        scale=(scene_width, 0.08, scene_depth),
        color=color.rgb32(74, 89, 106),
        texture_scale=(max(1, round(scene_width)), max(1, round(scene_depth))),
        parent=scene,
    )
    enable_scene_lighting(base)
    set_entity_texture(base, scene_settings.get("main_floor_texture", DEFAULT_MAIN_FLOOR_TEXTURE))

    def setting_float(key: str, fallback: str) -> float:
        try:
            return float(scene_settings.get(key, fallback))
        except (TypeError, ValueError):
            return float(fallback)

    light_state = {
        "enabled": scene_settings.get("light_enabled", DEFAULT_LIGHT_ENABLED) != "0",
        "x": setting_float("light_x", DEFAULT_LIGHT_X),
        "y": setting_float("light_y", DEFAULT_LIGHT_Y),
        "z": setting_float("light_z", DEFAULT_LIGHT_Z),
    }

    light_marker = Draggable(
        model="sphere",
        position=(light_state["x"], light_state["y"], light_state["z"]),
        scale=(0.34, 0.34, 0.34),
        color=color.rgb32(255, 224, 105),
        collider="sphere",
        parent=scene,
        plane_direction=(0, 1, 0),
        lock=(0, 1, 0),
        step=(0.05, 0, 0.05),
        enabled=False,
    )
    light_marker.default_color = color.rgb32(255, 224, 105)
    light_marker.hover_color = color.rgb32(255, 243, 165)
    light_marker.disabled_color = color.rgb32(120, 120, 120)
    light_marker.edit_type = "light_source"

    light_height_handle = Draggable(
        model="cube",
        position=(light_state["x"], light_state["y"] + 0.45, light_state["z"]),
        scale=(0.28, 0.28, 0.28),
        color=color.rgb32(255, 244, 170),
        collider="box",
        parent=scene,
        plane_direction=(0, 0, 1),
        lock=(1, 0, 1),
        step=(0, 0.05, 0),
        enabled=False,
    )
    light_height_handle.default_color = color.rgb32(255, 244, 170)
    light_height_handle.hover_color = color.rgb32(255, 255, 220)
    light_height_handle.edit_type = "light_height"
    shadow_bounds_box = Entity(
        model="cube",
        position=(scene_frame["center_x"], 2.2, scene_frame["center_z"]),
        scale=(scene_frame["width"] + 2.0, 5.0, scene_frame["depth"] + 2.0),
        visible=False,
        parent=scene,
    )

    def aim_edit_camera() -> None:
        camera.orthographic = True
        camera.fov = max(scene_frame["width"], scene_frame["depth"]) * 1.25
        camera.position = (
            camera_state["edit_x"],
            max(12.0, max(scene_frame["width"], scene_frame["depth"]) * 1.25),
            camera_state["edit_z"],
        )
        camera.rotation = (90, 0, 0)

    def aim_walk_camera() -> None:
        camera.orthographic = False
        camera.fov = 60
        camera.position = (
            camera_state["walk_x"],
            WALK_EYE_HEIGHT,
            camera_state["walk_z"],
        )
        camera.rotation = (camera_state["pitch"], camera_state["heading"], 0)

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

    def room_floor_color(room: dict):
        return color.rgb32(*hex_to_rgb(room.get("color", DEFAULT_ROOM_COLOR)))

    def chart_footprint(appliance: dict) -> tuple[float, float]:
        return (
            max(0.12, appliance["width"] * 0.72),
            max(0.12, appliance["depth"] * 0.72),
        )

    def appliance_footprint(appliance: dict) -> float:
        return max(appliance["width"], appliance["depth"])

    def device_chart_height(appliance: dict) -> float:
        return float(
            np.interp(
                [appliance["monthly_kwh"]],
                [0, max_device_kwh],
                [0.35, 3.8],
            )[0]
        )

    def room_name_scale(room: dict) -> float:
        longest = max((len(part) for part in room["room_name"].split()), default=1)
        fit_by_width = room["width"] / max(1.6, longest * 0.28)
        fit_by_depth = room["depth"] * 0.48
        return max(0.42, min(1.45, fit_by_width, fit_by_depth))

    def appliance_name_scale(appliance: dict) -> float:
        longest = max((len(part) for part in appliance["name"].split()), default=1)
        fit_by_size = appliance_footprint(appliance) * 1.15
        fit_by_text = 5.4 / max(5.0, longest)
        return max(0.34, min(0.82, fit_by_size, fit_by_text))

    def room_label_scale(room: dict) -> float:
        multiplier = 1.32 if camera_state["mode"] == "edit" else 0.78
        return room_name_scale(room) * multiplier

    def appliance_label_scale(appliance: dict) -> float:
        multiplier = 1.35 if camera_state["mode"] == "edit" else 0.72
        return appliance_name_scale(appliance) * multiplier

    def panel_size_for_text(text_value: str, scale: float, minimum: tuple[float, float]) -> tuple[float, float]:
        if hasattr(scale, "x"):
            scale = scale.x
        lines = text_value.splitlines() or [""]
        longest = max(len(line) for line in lines)
        width = max(minimum[0], min(0.82, longest * scale * 0.010 + 0.09))
        height = max(minimum[1], min(0.78, len(lines) * scale * 0.033 + 0.08))
        return (width, height)

    def sync_hud_panels() -> None:
        left_width, left_height = panel_size_for_text(
            f"{title.text}\n{info.text}", info.scale, (0.54, 0.13)
        )
        hud_left_bg.scale = (left_width, left_height)
        hud_left_bg.position = (-0.84 + left_width / 2 - 0.02, 0.415, 0.09)
        hud_left_accent.position = (-0.84 - 0.028, 0.415, 0.08)
        hud_left_accent.scale = (0.010, max(0.08, left_height - 0.045))
        right_width, right_height = panel_size_for_text(detail.text, detail.scale, (0.40, 0.20))
        hud_right_bg.scale = (right_width, right_height)
        hud_right_bg.position = (0.385 + right_width / 2 - 0.02, 0.445 - right_height / 2 + 0.02, 0.09)
        hud_right_accent.position = (0.385 - 0.028, 0.445 - right_height / 2 + 0.02, 0.08)
        hud_right_accent.scale = (0.010, max(0.12, right_height - 0.045))

    def select_room(item: dict) -> None:
        appliance_lines = item["appliances"] or ["Sem eletrodomesticos cadastrados."]
        selected["kind"] = "room"
        selected["view"] = item
        detail.text = (
            f"{item['room_name']}\n"
            f"Total: {item['monthly_kwh']:.1f} kWh/mes\n"
            f"Nivel: {consumption_color_name(item['monthly_kwh'])}\n"
            f"Aparelhos: {len(item['appliance_items'])}\n"
            f"Pos: X {item['x']:.2f}, Z {item['z']:.2f}\n"
            f"Tamanho: {item['width']:.2f} x {item['depth']:.2f} m\n\n"
            f"Cor: {item.get('color', DEFAULT_ROOM_COLOR)}\n"
            f"Textura: {item.get('floor_texture') or 'sem textura'}\n"
            f"Modo textura: {item.get('floor_texture_mode', DEFAULT_TEXTURE_MODE)}\n\n"
            + "\n".join(appliance_lines[:8])
        )
        sync_hud_panels()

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
            f"Dims: {appliance['width']:.2f} x {appliance['depth']:.2f} x {appliance['height']:.2f} m\n"
            f"Cor: {appliance.get('color') or 'consumo'}\n"
            f"Textura: {appliance.get('side_texture') or 'sem textura'}\n"
            f"Modo textura: {appliance.get('side_texture_mode', DEFAULT_TEXTURE_MODE)}"
        )
        sync_hud_panels()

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
        elif selected["kind"] == "light":
            select_light()

    def room_at_position(x: float, z: float) -> dict | None:
        for room in data:
            left, right, back, front = room_edges(room)
            if left <= x <= right and back <= z <= front:
                return room
        return None

    def update_walk_room_detail() -> None:
        room = room_at_position(camera_state["walk_x"], camera_state["walk_z"])
        room_id = room["room_id"] if room else None
        if walk_focus["room_id"] == room_id and selected["kind"] == "room":
            return
        walk_focus["room_id"] = room_id
        if room:
            select_room(room)

    def format_appliance_info(appliance: dict, room: dict) -> str:
        return (
            f"Comodo: {room['room_name']}\n"
            f"Consumo: {appliance['monthly_kwh']:.1f} kWh/mes\n"
            f"Potencia: {appliance['power_watts']:.0f} W\n"
            f"Horas por dia: {appliance['hours_per_day']:.1f}\n"
            f"Posicao: X {appliance['x']:.2f}, Z {appliance['z']:.2f}\n"
            f"Dims: {appliance['width']:.2f} x {appliance['depth']:.2f} x {appliance['height']:.2f} m\n\n"
            "Pressione E para fechar."
        )

    def close_device_info() -> None:
        device_info_panel.enabled = False
        device_info_accent.enabled = False
        device_info_title.enabled = False
        device_info_text.enabled = False

    def focused_appliance_view() -> dict | None:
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

    def open_focused_device_info() -> None:
        view = focused_appliance_view()
        if not view:
            return
        select_appliance(view["data"], view["room"])
        device_info_title.text = view["data"]["name"]
        device_info_text.text = format_appliance_info(view["data"], view["room"])
        panel_width, panel_height = panel_size_for_text(
            f"{device_info_title.text}\n{device_info_text.text}",
            device_info_text.scale,
            (0.62, 0.40),
        )
        panel_width = min(0.78, max(0.62, panel_width))
        panel_height = min(0.58, max(0.40, panel_height))
        device_info_panel.scale = (panel_width, panel_height)
        device_info_accent.scale = (0.012, panel_height - 0.06)
        device_info_accent.x = -panel_width / 2 + 0.018
        device_info_title.x = -panel_width / 2 + 0.055
        device_info_title.y = panel_height / 2 - 0.075
        device_info_text.x = -panel_width / 2 + 0.055
        device_info_text.y = panel_height / 2 - 0.155
        device_info_panel.enabled = True
        device_info_accent.enabled = True
        device_info_title.enabled = True
        device_info_text.enabled = True

    def update_inspect_prompt() -> None:
        show_prompt = camera_state["mode"] == "walk" and not device_info_panel.enabled
        if show_prompt:
            view = focused_appliance_view()
            show_prompt = view is not None
            if view:
                inspect_prompt_text.text = f"E  Inspecionar {view['data']['name']}"
                width, _height = panel_size_for_text(inspect_prompt_text.text, inspect_prompt_text.scale, (0.34, 0.072))
                inspect_prompt_bg.scale = (width, 0.072)
                inspect_prompt_bg.position = (0, -0.405, 0.07)
                inspect_prompt_text.position = (-width / 2 + 0.035, -0.421, -0.02)
        inspect_prompt_bg.enabled = show_prompt
        inspect_prompt_text.enabled = show_prompt

    def clamp_value(value: float, minimum: float, maximum: float) -> float:
        return max(minimum, min(maximum, value))

    def light_bounds() -> tuple[float, float, float, float]:
        reach = max(scene_frame["width"], scene_frame["depth"])
        return (
            scene_frame["center_x"] - reach,
            scene_frame["center_x"] + reach,
            scene_frame["center_z"] - reach,
            scene_frame["center_z"] + reach,
        )

    def apply_scene_light() -> None:
        min_x, max_x, min_z, max_z = light_bounds()
        light_state["x"] = clamp_value(light_state["x"], min_x, max_x)
        light_state["z"] = clamp_value(light_state["z"], min_z, max_z)
        light_state["y"] = clamp_value(light_state["y"], 0.6, 8.0)
        light_enabled = light_state["enabled"]
        source_light.enabled = light_enabled
        sun.enabled = light_enabled
        ambient_light.color = (
            ambient_with_shadows if light_enabled else ambient_without_shadows
        )
        source_light.color = direct_light_color if light_enabled else disabled_light_color
        sun.color = direct_light_color if light_enabled else disabled_light_color
        try:
            sun.shadows = light_enabled
        except Exception:
            pass
        source_light.position = (light_state["x"], light_state["y"], light_state["z"])
        sun.position = (light_state["x"], light_state["y"], light_state["z"])
        light_marker.position = (light_state["x"], light_state["y"], light_state["z"])
        light_height_handle.position = (
            light_state["x"],
            light_state["y"] + 0.45,
            light_state["z"],
        )
        light_marker.color = (
            light_marker.default_color if light_enabled else light_marker.disabled_color
        )
        target_x = scene_frame["center_x"]
        target_z = scene_frame["center_z"]
        shadow_bounds_box.position = (target_x, 2.2, target_z)
        shadow_bounds_box.scale = (
            scene_frame["width"] + 2.0,
            5.0,
            scene_frame["depth"] + 2.0,
        )
        sun.look_at(Vec3(target_x, 0, target_z))
        if light_enabled:
            sun.update_bounds(shadow_bounds_box)

    def persist_scene_light() -> None:
        update_scene_setting("light_enabled", "1" if light_state["enabled"] else "0")
        update_scene_setting("light_x", f"{light_state['x']:.3f}")
        update_scene_setting("light_y", f"{light_state['y']:.3f}")
        update_scene_setting("light_z", f"{light_state['z']:.3f}")

    def select_light() -> None:
        selected["kind"] = "light"
        selected["view"] = light_state
        detail.text = (
            "Luz da cena\n"
            f"Estado: {'ligada' if light_state['enabled'] else 'desligada'}\n"
            f"Origem: X {light_state['x']:.2f}, Y {light_state['y']:.2f}, Z {light_state['z']:.2f}\n"
            "Arraste a esfera para X/Z e o cubo para altura."
        )
        sync_hud_panels()

    def move_light_from_marker() -> None:
        light_state["x"] = light_marker.x
        light_state["z"] = light_marker.z
        apply_scene_light()
        if selected["kind"] == "light":
            select_light()

    def resize_light_from_handle() -> None:
        light_state["y"] = light_height_handle.y - 0.45
        apply_scene_light()
        if selected["kind"] == "light":
            select_light()

    def toggle_scene_light() -> None:
        light_state["enabled"] = not light_state["enabled"]
        apply_scene_light()
        persist_scene_light()
        select_light()

    def adjust_light_height(delta: float) -> None:
        light_state["y"] = clamp_value(light_state["y"] + delta, 0.6, 8.0)
        apply_scene_light()
        persist_scene_light()
        select_light()

    light_marker.drop = persist_scene_light
    light_height_handle.drop = persist_scene_light
    apply_scene_light()

    def save_before_process_exit() -> None:
        if save_state["exiting"]:
            return
        save_state["exiting"] = True
        try:
            persist_all_layouts()
        except Exception:
            pass

    def save_and_user_exit() -> None:
        save_before_process_exit()
        raise SystemExit

    app.userExit = save_and_user_exit
    atexit.register(save_before_process_exit)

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
        padding = 0.0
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

    def room_layout_overlaps(
        room: dict, x: float, z: float, width: float, depth: float, padding: float = 0.0
    ) -> bool:
        left = x - width / 2
        right = x + width / 2
        back = z - depth / 2
        front = z + depth / 2
        for other in data:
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
        room: dict, requested_x: float, requested_z: float, previous_state
    ) -> tuple[float, float]:
        previous_x, previous_z, width, depth = previous_state
        travel_distance = math.hypot(requested_x - previous_x, requested_z - previous_z)
        steps = max(8, min(96, int(travel_distance / 0.08) + 1))
        hit_t = None
        for step in range(1, steps + 1):
            t = step / steps
            test_x = previous_x + (requested_x - previous_x) * t
            test_z = previous_z + (requested_z - previous_z) * t
            if room_layout_overlaps(room, test_x, test_z, width, depth):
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
            if room_layout_overlaps(room, test_x, test_z, width, depth):
                high = mid
            else:
                low = mid
        return (
            previous_x + (requested_x - previous_x) * low,
            previous_z + (requested_z - previous_z) * low,
        )

    def clamp_room_resize(
        room: dict,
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
            room, requested_x, requested_z, requested_width, requested_depth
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
            if room_layout_overlaps(room, test_x, test_z, test_width, test_depth):
                high = mid
            else:
                low = mid
        return (
            previous_width + (requested_width - previous_width) * low,
            previous_depth + (requested_depth - previous_depth) * low,
        )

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
        max_x_offset = max(0.0, room["width"] / 2 - appliance["width"] / 2)
        max_z_offset = max(0.0, room["depth"] / 2 - appliance["depth"] / 2)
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
                appliance["id"],
                appliance["x"],
                appliance["z"],
                appliance["width"],
                appliance["depth"],
                appliance["height"],
            )

    def save_appliance_view(view: dict) -> None:
        appliance = view["data"]
        update_appliance_layout(
            appliance["id"],
            appliance["x"],
            appliance["z"],
            appliance["width"],
            appliance["depth"],
            appliance["height"],
        )

    def persist_room_data(room: dict) -> None:
        update_room_layout(
            room["room_id"], room["x"], room["z"], room["width"], room["depth"]
        )

    def persist_appliance_data(appliance: dict) -> None:
        update_appliance_layout(
            appliance["id"],
            appliance["x"],
            appliance["z"],
            appliance["width"],
            appliance["depth"],
            appliance["height"],
        )

    def persist_all_layouts() -> None:
        for view in room_views:
            if getattr(view["floor"], "dragging", False):
                move_room_from_floor(view)
            if getattr(view["handle"], "dragging", False):
                resize_room_from_handle(view)
            room = view["data"]
            view["resize_anchor"] = None
            view["last_good"] = capture_room_state(room)
            view["last_overlap"] = room_overlap_area(room)
            persist_room_data(room)

        for view in appliance_views:
            if getattr(view["entity"], "dragging", False):
                move_appliance_from_entity(view)
            if getattr(view["handle"], "dragging", False):
                resize_appliance_from_handle(view)
            if getattr(view["height_handle"], "dragging", False):
                resize_appliance_height_from_handle(view)
            save_appliance_view(view)
        if getattr(light_marker, "dragging", False):
            move_light_from_marker()
        if getattr(light_height_handle, "dragging", False):
            resize_light_from_handle()
        persist_scene_light()

    def quit_3d_view() -> None:
        if not save_state["exiting"]:
            save_state["exiting"] = True
            persist_all_layouts()
        application.quit()

    def apply_appliance_style(view: dict) -> None:
        appliance = view["data"]
        usage_ratio = 0 if max_device_kwh == 0 else appliance["monthly_kwh"] / max_device_kwh
        usage_color = heat_color(usage_ratio)
        entity = view["entity"]
        entity.default_color = appliance_rgb(appliance, usage_color)
        entity.hover_color = brighten(entity.default_color, 38)
        entity.color = entity.default_color
        set_entity_texture(entity, appliance.get("side_texture", ""))
        entity.texture_scale = texture_scale_for_mode(
            appliance.get("side_texture_mode", DEFAULT_TEXTURE_MODE),
            (
                max(1, round(appliance["width"] * 2)),
                max(1, round(appliance["height"] * 2)),
            ),
        )

    def apply_room_color(view: dict) -> None:
        floor = view["floor"]
        floor.default_color = room_floor_color(view["data"])
        floor.hover_color = brighten(floor.default_color)
        floor.color = floor.default_color

    def apply_room_texture(view: dict) -> None:
        room = view["data"]
        floor = view["floor"]
        set_entity_texture(floor, room.get("floor_texture", DEFAULT_ROOM_TEXTURE))
        floor.texture_scale = texture_scale_for_mode(
            room.get("floor_texture_mode", DEFAULT_TEXTURE_MODE),
            (max(1, round(room["width"])), max(1, round(room["depth"]))),
        )

    def apply_main_floor_texture() -> None:
        set_entity_texture(base, scene_settings.get("main_floor_texture", DEFAULT_MAIN_FLOOR_TEXTURE))
        base.texture_scale = texture_scale_for_mode(
            scene_settings.get("main_floor_texture_mode", DEFAULT_TEXTURE_MODE),
            (
                max(1, round(scene_frame["width"])),
                max(1, round(scene_frame["depth"])),
            ),
        )

    def apply_sky_color() -> None:
        window.color = color.rgb32(
            *parse_hex_color(scene_settings.get("sky_color", DEFAULT_SKY_COLOR), DEFAULT_SKY_COLOR)
        )

    def selected_room_view() -> dict | None:
        selected_item = selected["view"]
        if selected["kind"] == "appliance" and selected_item:
            room_id = selected_item["room_id"]
        elif selected["kind"] == "room" and selected_item:
            room_id = selected_item["room_id"]
        else:
            return None
        return next(
            (view for view in room_views if view["data"]["room_id"] == room_id),
            None,
        )

    def cycle_selected_room_color() -> None:
        view = selected_room_view()
        if not view:
            return
        room = view["data"]
        current = room.get("color", DEFAULT_ROOM_COLOR)
        try:
            index = room_color_palette.index(current)
        except ValueError:
            index = -1
        room["color"] = room_color_palette[(index + 1) % len(room_color_palette)]
        update_room_color(room["room_id"], room["color"])
        apply_room_color(view)
        select_room(room)

    def cycle_value(current: str, values: tuple[str, ...]) -> str:
        try:
            index = values.index(current)
        except ValueError:
            index = -1
        return values[(index + 1) % len(values)]

    def cycle_selected_room_texture() -> None:
        view = selected_room_view()
        if not view:
            return
        room = view["data"]
        room["floor_texture"] = cycle_value(
            room.get("floor_texture", DEFAULT_ROOM_TEXTURE), texture_palette
        )
        update_room_texture(room["room_id"], room["floor_texture"])
        apply_room_texture(view)
        select_room(room)

    def cycle_selected_room_texture_mode() -> None:
        view = selected_room_view()
        if not view:
            return
        room = view["data"]
        room["floor_texture_mode"] = cycle_value(
            room.get("floor_texture_mode", DEFAULT_TEXTURE_MODE), ("repeat", "stretch")
        )
        update_room_texture_mode(room["room_id"], room["floor_texture_mode"])
        apply_room_texture(view)
        select_room(room)

    def selected_appliance_view() -> dict | None:
        if selected["kind"] != "appliance" or not selected["view"]:
            return None
        appliance_id = selected["view"]["id"]
        return next(
            (view for view in appliance_views if view["data"]["id"] == appliance_id),
            None,
        )

    def cycle_selected_appliance_color() -> None:
        view = selected_appliance_view()
        if not view:
            return
        appliance = view["data"]
        current = appliance.get("color", "")
        appliance["color"] = cycle_value(current, appliance_color_palette)
        update_appliance_style(
            appliance["id"],
            appliance["color"],
            appliance.get("side_texture", ""),
            appliance.get("side_texture_mode", DEFAULT_TEXTURE_MODE),
        )
        apply_appliance_style(view)
        select_appliance(appliance, view["room"])

    def cycle_selected_appliance_texture() -> None:
        view = selected_appliance_view()
        if not view:
            return
        appliance = view["data"]
        appliance["side_texture"] = cycle_value(
            appliance.get("side_texture", ""), texture_palette
        )
        update_appliance_style(
            appliance["id"],
            appliance.get("color", ""),
            appliance["side_texture"],
            appliance.get("side_texture_mode", DEFAULT_TEXTURE_MODE),
        )
        apply_appliance_style(view)
        select_appliance(appliance, view["room"])

    def cycle_selected_appliance_texture_mode() -> None:
        view = selected_appliance_view()
        if not view:
            return
        appliance = view["data"]
        appliance["side_texture_mode"] = cycle_value(
            appliance.get("side_texture_mode", DEFAULT_TEXTURE_MODE),
            ("repeat", "stretch"),
        )
        update_appliance_style(
            appliance["id"],
            appliance.get("color", ""),
            appliance.get("side_texture", ""),
            appliance["side_texture_mode"],
        )
        apply_appliance_style(view)
        select_appliance(appliance, view["room"])

    def cycle_main_floor_texture() -> None:
        scene_settings["main_floor_texture"] = cycle_value(
            scene_settings.get("main_floor_texture", DEFAULT_MAIN_FLOOR_TEXTURE),
            texture_palette,
        )
        update_scene_setting("main_floor_texture", scene_settings["main_floor_texture"])
        apply_main_floor_texture()

    def cycle_main_floor_texture_mode() -> None:
        scene_settings["main_floor_texture_mode"] = cycle_value(
            scene_settings.get("main_floor_texture_mode", DEFAULT_TEXTURE_MODE),
            ("repeat", "stretch"),
        )
        update_scene_setting("main_floor_texture_mode", scene_settings["main_floor_texture_mode"])
        apply_main_floor_texture()

    def cycle_sky_color() -> None:
        scene_settings["sky_color"] = cycle_value(
            scene_settings.get("sky_color", DEFAULT_SKY_COLOR),
            sky_color_palette,
        )
        update_scene_setting("sky_color", scene_settings["sky_color"])
        apply_sky_color()

    def sync_appliance_view(view: dict) -> None:
        room = view["room"]
        appliance = view["data"]
        clamp_appliance_to_room(appliance, room)
        world_x = room["x"] + appliance["x"]
        world_z = room["z"] + appliance["z"]
        width = appliance["width"]
        depth = appliance["depth"]
        height = appliance["height"]
        entity = view["entity"]
        entity.min_x = room["x"] - room["width"] / 2 + width / 2
        entity.max_x = room["x"] + room["width"] / 2 - width / 2
        entity.min_z = room["z"] - room["depth"] / 2 + depth / 2
        entity.max_z = room["z"] + room["depth"] / 2 - depth / 2
        entity.position = (world_x, height / 2, world_z)
        entity.scale = (width, height, depth)
        view["handle"].position = (world_x + width / 2, max(0.18, height + 0.10), world_z + depth / 2)
        view["height_handle"].position = (world_x, height + 0.24, world_z)
        chart_width, chart_depth = chart_footprint(appliance)
        chart_base_y = height + 0.18
        for bar in view["bars"]:
            bar.x = world_x
            bar.z = world_z
            bar.y = chart_base_y + bar.target_y
            bar.scale_x = chart_width
            bar.scale_z = chart_depth
            bar.color = bar.default_color
        view["kwh_label"].position = (
            world_x,
            chart_base_y + view["height"] + 0.34,
            world_z,
        )
        view["label"].position = (world_x, chart_base_y + view["height"] + 0.70, world_z)
        view["label"].scale = appliance_label_scale(appliance)
        view["kwh_label"].scale = 0.48 if camera_state["mode"] == "walk" else 0.58

    def sync_room_view(view: dict) -> None:
        room = view["data"]
        floor = view["floor"]
        floor.position = (room["x"], -0.05, room["z"])
        floor.scale = (room["width"], 0.1, room["depth"])
        floor.texture_scale = texture_scale_for_mode(
            room.get("floor_texture_mode", DEFAULT_TEXTURE_MODE),
            (max(1, round(room["width"])), max(1, round(room["depth"]))),
        )
        view["handle"].position = (
            room["x"] + room["width"] / 2,
            0.16,
            room["z"] + room["depth"] / 2,
        )
        view["room_label"].position = (room["x"], 0.12, room["z"])
        view["room_label"].scale = room_label_scale(room)
        view["top_label"].position = (room["x"], view["height"] + 0.45, room["z"])
        view["kwh_label"].position = (room["x"], view["height"] + 0.12, room["z"])
        for appliance_view in view["appliance_views"]:
            sync_appliance_view(appliance_view)
        update_base_from_rooms()
        apply_main_floor_texture()
        apply_scene_light()

    def set_room_chart_visible(view: dict, visible: bool) -> None:
        view["top_label"].enabled = False
        view["kwh_label"].enabled = False

    def set_appliance_chart_visible(view: dict, visible: bool) -> None:
        for bar in view["bars"]:
            bar.enabled = visible
        view["kwh_label"].enabled = visible

    def restore_all_charts() -> None:
        for room_view in room_views:
            set_room_chart_visible(
                room_view,
                camera_state["mode"] != "edit" and camera_state["charts_visible"],
            )
        for appliance_view in appliance_views:
            set_appliance_chart_visible(
                appliance_view,
                camera_state["mode"] != "edit" and camera_state["charts_visible"],
            )

    def move_room_from_floor(view: dict) -> None:
        room = view["data"]
        floor = view["floor"]
        room["x"], room["z"] = clamp_room_move(room, floor.x, floor.z, view["last_good"])
        if room_overlaps_other(room):
            restore_room_state(room, view["last_good"])
        else:
            view["last_good"] = capture_room_state(room)
            view["last_overlap"] = 0.0
            persist_room_data(room)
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
        width, depth = clamp_room_resize(
            room,
            opposite_x,
            opposite_z,
            handle.x - opposite_x,
            handle.z - opposite_z,
            view["last_good"],
        )
        room["x"] = opposite_x + width / 2
        room["z"] = opposite_z + depth / 2
        room["width"] = width
        room["depth"] = depth
        if room_overlaps_other(room):
            restore_room_state(room, view["last_good"])
        else:
            view["last_good"] = capture_room_state(room)
            view["last_overlap"] = 0.0
            persist_room_data(room)
        sync_room_view(view)
        refresh_selected_detail()

    def move_appliance_from_entity(view: dict) -> None:
        appliance = view["data"]
        room = view["room"]
        entity = view["entity"]
        appliance["x"] = entity.x - room["x"]
        appliance["z"] = entity.z - room["z"]
        clamp_appliance_to_room(appliance, room)
        persist_appliance_data(appliance)
        sync_appliance_view(view)
        refresh_selected_detail()

    def resize_appliance_from_handle(view: dict) -> None:
        appliance = view["data"]
        room = view["room"]
        handle = view["handle"]
        entity = view["entity"]
        max_width = max(
            MIN_APPLIANCE_SIZE,
            min(MAX_APPLIANCE_SIZE, room["width"] - 0.08),
        )
        max_depth = max(
            MIN_APPLIANCE_SIZE,
            min(MAX_APPLIANCE_SIZE, room["depth"] - 0.08),
        )
        appliance["width"] = clamp_value(abs(handle.x - entity.x) * 2, MIN_APPLIANCE_SIZE, max_width)
        appliance["depth"] = clamp_value(abs(handle.z - entity.z) * 2, MIN_APPLIANCE_SIZE, max_depth)
        appliance["size"] = max(appliance["width"], appliance["depth"])
        clamp_appliance_to_room(appliance, room)
        persist_appliance_data(appliance)
        sync_appliance_view(view)
        refresh_selected_detail()

    def resize_appliance_height_from_handle(view: dict) -> None:
        appliance = view["data"]
        room = view["room"]
        handle = view["height_handle"]
        appliance["height"] = clamp_value(handle.y - 0.24, MIN_APPLIANCE_SIZE, MAX_APPLIANCE_HEIGHT)
        appliance["size"] = max(appliance["width"], appliance["depth"])
        clamp_appliance_to_room(appliance, room)
        persist_appliance_data(appliance)
        sync_appliance_view(view)
        refresh_selected_detail()

    def adjust_selected_appliance_height(delta: float) -> None:
        view = selected_appliance_view()
        if not view:
            return
        appliance = view["data"]
        appliance["height"] = clamp_value(
            appliance["height"] + delta, MIN_APPLIANCE_SIZE, MAX_APPLIANCE_HEIGHT
        )
        appliance["size"] = max(appliance["width"], appliance["depth"])
        sync_appliance_view(view)
        save_appliance_view(view)
        select_appliance(appliance, view["room"])

    def refresh_appliance_chart(view: dict) -> None:
        appliance = view["data"]
        target_height = device_chart_height(appliance)
        view["height"] = target_height
        segment_count = max(1, len(view["bars"]))
        segment_gap = 0.025
        segment_height = max(
            0.06, (target_height - segment_gap * (segment_count - 1)) / segment_count
        )
        for segment, bar in enumerate(view["bars"]):
            bar.target_height = segment_height
            bar.target_y = (segment + 0.5) * (segment_height + segment_gap)
            bar.scale_y = segment_height
        view["kwh_label"].text = f"{appliance['monthly_kwh']:.1f} kWh"
        sync_appliance_view(view)

    def sync_after_draggable_update(entity, callback, view: dict) -> None:
        draggable_update = entity.update

        def update_entity() -> None:
            draggable_update()
            if entity.dragging:
                callback(view)

        entity.update = update_entity

    def make_appliance_view(appliance: dict, room: dict) -> dict:
        world_x = room["x"] + appliance["x"]
        world_z = room["z"] + appliance["z"]
        usage_ratio = 0 if max_device_kwh == 0 else appliance["monthly_kwh"] / max_device_kwh
        device_color = appliance_rgb(appliance, heat_color(usage_ratio))
        target_height = device_chart_height(appliance)
        entity = Draggable(
            model="cube",
            position=(world_x, appliance["height"] / 2, world_z),
            scale=(appliance["width"], appliance["height"], appliance["depth"]),
            color=device_color,
            collider="box",
            parent=scene,
            plane_direction=(0, 1, 0),
            lock=(0, 1, 0),
            step=(0.05, 0, 0.05),
        )
        enable_scene_lighting(entity)
        entity.default_color = device_color
        entity.hover_color = brighten(device_color, 38)
        entity.edit_type = "appliance"
        entity.appliance_data = appliance
        entity.room_data = room
        set_entity_texture(entity, appliance.get("side_texture", ""))
        handle = Draggable(
            model="cube",
            position=(world_x + appliance["width"] / 2, appliance["height"] + 0.10, world_z + appliance["depth"] / 2),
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
        height_handle = Draggable(
            model="cube",
            position=(world_x, appliance["height"] + 0.24, world_z),
            scale=(0.22, 0.22, 0.22),
            color=color.rgb32(255, 214, 102),
            collider="box",
            parent=scene,
            plane_direction=(0, 0, 1),
            lock=(1, 0, 1),
            step=(0, 0.05, 0),
        )
        height_handle.default_color = color.rgb32(255, 214, 102)
        height_handle.hover_color = color.rgb32(255, 235, 155)
        height_handle.edit_type = "appliance_height"
        height_handle.appliance_data = appliance
        height_handle.room_data = room
        chart_width, chart_depth = chart_footprint(appliance)
        segment_count = 7
        segment_gap = 0.025
        segment_height = max(
            0.06, (target_height - segment_gap * (segment_count - 1)) / segment_count
        )
        appliance_bars = []
        for segment in range(segment_count):
            segment_ratio = segment / max(1, segment_count - 1)
            heat = min(1.0, usage_ratio * 0.65 + segment_ratio * 0.35)
            red, green, blue = heat_color(heat).rgb32
            segment_color = color.rgba32(red, green, blue, 150)
            segment_y = (segment + 0.5) * (segment_height + segment_gap)
            bar = Entity(
                model="cube",
                position=(world_x, appliance["height"] + 0.18 + segment_y, world_z),
                scale=(chart_width, segment_height, chart_depth),
                color=segment_color,
                collider="box",
                parent=scene,
            )
            enable_scene_lighting(bar)
            bar.target_height = segment_height
            bar.target_y = segment_y
            bar.default_color = segment_color
            bar.hover_color = brighten(segment_color)
            bar.pressed_color = color.rgb32(255, 255, 255)
            bar.room_data = room
            bar.appliance_data = appliance
            bars.append(bar)
            appliance_bars.append(bar)
        kwh_label = Text(
            text=f"{appliance['monthly_kwh']:.1f} kWh",
            position=(world_x, appliance["height"] + 0.18 + target_height + 0.34, world_z),
            origin=(0, 0),
            scale=0.48 if camera_state["mode"] == "walk" else 0.58,
            color=color.rgb32(226, 235, 246),
            billboard=True,
            always_on_top=True,
            render_queue=2,
            parent=scene,
        )
        label = Text(
            text=appliance["name"],
            position=(world_x, appliance["height"] + 0.18 + target_height + 0.70, world_z),
            origin=(0, 0),
            scale=appliance_label_scale(appliance),
            color=color.rgb32(245, 247, 250),
            billboard=True,
            always_on_top=True,
            render_queue=2,
            parent=scene,
        )
        view = {
            "data": appliance,
            "room": room,
            "entity": entity,
            "handle": handle,
            "height_handle": height_handle,
            "label": label,
            "kwh_label": kwh_label,
            "bars": appliance_bars,
            "height": target_height,
        }
        entity.appliance_view = view
        handle.appliance_view = view
        height_handle.appliance_view = view
        entity.drop = lambda view=view: save_appliance_view(view)
        handle.drop = lambda view=view: save_appliance_view(view)
        height_handle.drop = lambda view=view: save_appliance_view(view)
        sync_after_draggable_update(entity, move_appliance_from_entity, view)
        sync_after_draggable_update(handle, resize_appliance_from_handle, view)
        sync_after_draggable_update(height_handle, resize_appliance_height_from_handle, view)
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
            color=room_floor_color(item),
            texture_scale=(max(1, round(room_width)), max(1, round(room_depth))),
            collider="box",
            parent=scene,
            plane_direction=(0, 1, 0),
            lock=(0, 1, 0),
            step=(0.05, 0, 0.05),
        )
        enable_scene_lighting(floor)
        floor.room_data = item
        floor.edit_type = "room"
        floor.default_color = room_floor_color(item)
        floor.hover_color = brighten(floor.default_color)
        set_entity_texture(floor, item.get("floor_texture", DEFAULT_ROOM_TEXTURE))

        room_bars = []

        room_label = Text(
            text=item["room_name"],
            position=(x, 0.12, z),
            rotation=(90, 0, 0),
            origin=(0, 0),
            scale=room_label_scale(item),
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
            enabled=False,
            parent=scene,
        )
        kwh_label = Text(
            text=f"{item['monthly_kwh']:.1f} kWh",
            position=(x, target_height + 0.12, z),
            origin=(0, 0),
            scale=0.62,
            color=color.rgb32(226, 235, 246),
            billboard=True,
            enabled=False,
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
        sync_after_draggable_update(floor, move_room_from_floor, view)
        sync_after_draggable_update(room_handle, resize_room_from_handle, view)
        view["appliance_views"] = [
            make_appliance_view(appliance, item) for appliance in item["appliance_items"]
        ]
        room_views.append(view)

    def animate_bars() -> None:
        index = 0
        for view in appliance_views:
            appliance = view["data"]
            room = view["room"]
            world_x = room["x"] + appliance["x"]
            world_z = room["z"] + appliance["z"]
            base_y = appliance["height"] + 0.18
            for bar in view["bars"]:
                bar.x = world_x
                bar.z = world_z
                bar.scale_y = 0.05
                bar.y = base_y + 0.04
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
                    base_y + bar.target_y,
                    duration=0.75,
                    curve=curve.out_expo,
                    delay=delay,
                )
                index += 1

    def refresh_energy_visuals() -> None:
        for view in room_views:
            room = view["data"]
            room["appliances"] = [
                f"{item['data']['name']}: {item['data']['monthly_kwh']:.1f} kWh/mes"
                for item in view["appliance_views"]
            ]
            for appliance_view in view["appliance_views"]:
                refresh_appliance_chart(appliance_view)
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

    def any_dragging() -> bool:
        if light_marker.dragging or light_height_handle.dragging:
            return True
        for view in room_views:
            if view["floor"].dragging or view["handle"].dragging:
                return True
        return any(
            view["entity"].dragging
            or view["handle"].dragging
            or view["height_handle"].dragging
            for view in appliance_views
        )

    def set_edit_enabled(enabled: bool) -> None:
        was_editing = camera_state["mode"] == "edit"
        if was_editing and not enabled:
            persist_all_layouts()
        camera_state["mode"] = "edit" if enabled else "walk"
        info.text = (
            "Modo edicao: L luz, PgUp/PgDn altura, Y/N/M modo textura, C/T/F/G cores/texturas."
            if enabled
            else "Modo passeio: mouse olha, W/A/S/D andam, E inspeciona aparelho, H graficos, L luz, Tab edita."
        )
        sync_hud_panels()
        mouse.locked = not enabled
        mouse.visible = enabled
        for bar in bars:
            bar.collision = False
        light_marker.enabled = enabled
        light_marker.collision = enabled
        light_height_handle.enabled = enabled
        light_height_handle.collision = enabled
        apply_scene_light()
        for view in room_views:
            view["floor"].collision = enabled
            view["handle"].enabled = enabled
            view["handle"].collision = enabled
            set_room_chart_visible(view, (not enabled) and camera_state["charts_visible"])
            apply_room_texture(view)
            sync_room_view(view)
        for view in appliance_views:
            view["entity"].collision = enabled
            view["handle"].enabled = enabled
            view["handle"].collision = enabled
            view["height_handle"].enabled = enabled
            view["height_handle"].collision = enabled
            apply_appliance_style(view)
            set_appliance_chart_visible(view, (not enabled) and camera_state["charts_visible"])
            sync_appliance_view(view)
        aim_camera()
        close_device_info()

    def input(key: str) -> None:
        key = key.lower()
        if key == "l up":
            camera_state["light_key_down"] = False
            return
        if key == "l down":
            key = "l"
        if key == "tab" and not any_dragging():
            set_edit_enabled(camera_state["mode"] != "edit")
        elif key == "c" and camera_state["mode"] == "edit":
            cycle_selected_room_color()
        elif key == "t" and camera_state["mode"] == "edit":
            cycle_selected_room_texture()
        elif key == "f" and camera_state["mode"] == "edit":
            cycle_selected_appliance_color()
        elif key == "g" and camera_state["mode"] == "edit":
            cycle_selected_appliance_texture()
        elif key == "y" and camera_state["mode"] == "edit":
            cycle_selected_room_texture_mode()
        elif key == "n" and camera_state["mode"] == "edit":
            cycle_selected_appliance_texture_mode()
        elif key == "b" and camera_state["mode"] == "edit":
            cycle_main_floor_texture()
        elif key == "m" and camera_state["mode"] == "edit":
            cycle_main_floor_texture_mode()
        elif key == "v" and camera_state["mode"] == "edit":
            cycle_sky_color()
        elif key == "l":
            if camera_state["light_key_down"]:
                return
            camera_state["light_key_down"] = True
            toggle_scene_light()
        elif key in {"page up", "+", "="} and camera_state["mode"] == "edit":
            if selected["kind"] == "light":
                adjust_light_height(0.15)
            else:
                adjust_selected_appliance_height(0.10)
        elif key in {"page down", "-", "_"} and camera_state["mode"] == "edit":
            if selected["kind"] == "light":
                adjust_light_height(-0.15)
            else:
                adjust_selected_appliance_height(-0.10)
        elif key == "h" and camera_state["mode"] == "walk":
            camera_state["charts_visible"] = not camera_state["charts_visible"]
            restore_all_charts()
        elif key == "e" and camera_state["mode"] == "walk":
            if device_info_panel.enabled:
                close_device_info()
            else:
                open_focused_device_info()
        elif camera_state["mode"] == "walk":
            if key == "escape":
                if device_info_panel.enabled:
                    close_device_info()
                else:
                    quit_3d_view()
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
            if edit_type.startswith("light"):
                select_light()
            elif edit_type == "appliance" and selected_appliance and selected_room:
                select_appliance(selected_appliance, selected_room)
            elif edit_type.startswith("appliance") and selected_appliance and selected_room:
                select_appliance(selected_appliance, selected_room)
            elif selected_room:
                mouse.hovered_entity.color = getattr(
                    mouse.hovered_entity, "pressed_color", mouse.hovered_entity.color
                )
                select_room(selected_room)
        elif key == "escape":
            if device_info_panel.enabled:
                close_device_info()
            else:
                quit_3d_view()

    def update() -> None:
        dragging = any_dragging()
        if held_keys["l"] and not camera_state["light_key_down"]:
            camera_state["light_key_down"] = True
            toggle_scene_light()
        elif not held_keys["l"]:
            camera_state["light_key_down"] = False

        if camera_state["mode"] == "walk":
            if mouse.locked:
                camera_state["heading"] += mouse.velocity[0] * walk_mouse_sensitivity
                camera_state["pitch"] = clamp_value(
                    camera_state["pitch"] - mouse.velocity[1] * walk_mouse_sensitivity,
                    -55.0,
                    55.0,
                )
            turn = held_keys["right arrow"] - held_keys["left arrow"]
            if turn:
                camera_state["heading"] += turn * WALK_TURN_SPEED * time.dt
            forward = held_keys["w"] - held_keys["s"]
            strafe = held_keys["d"] - held_keys["a"]
            if forward or strafe or turn or mouse.velocity[0] or mouse.velocity[1]:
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
            update_walk_room_detail()
            update_inspect_prompt()
            return

        update_inspect_prompt()

        if light_marker.dragging:
            move_light_from_marker()
        if light_height_handle.dragging:
            resize_light_from_handle()

        if not dragging:
            pan_x = held_keys["d"] - held_keys["a"]
            pan_z = held_keys["w"] - held_keys["s"]
            if pan_x or pan_z:
                pan_speed = max(3.0, max(scene_frame["width"], scene_frame["depth"]) * 0.45)
                camera_state["edit_x"] += pan_x * pan_speed * time.dt
                camera_state["edit_z"] += pan_z * pan_speed * time.dt
                aim_camera()

        hovered = mouse.hovered_entity
        if light_marker.enabled:
            if light_state["enabled"]:
                light_marker.color = (
                    light_marker.hover_color
                    if hovered == light_marker
                    else light_marker.default_color
                )
            else:
                light_marker.color = light_marker.disabled_color
            light_height_handle.color = (
                light_height_handle.hover_color
                if hovered == light_height_handle
                else light_height_handle.default_color
            )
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
            height_handle = view["height_handle"]
            entity.color = entity.hover_color if hovered == entity else entity.default_color
            handle.color = handle.hover_color if hovered == handle else handle.default_color
            height_handle.color = (
                height_handle.hover_color
                if hovered == height_handle
                else height_handle.default_color
            )

    __main__.input = input
    __main__.update = update
    set_edit_enabled(False)
    animate_bars()
    select_room(data[0])
    app.run()
