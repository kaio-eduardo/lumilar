from __future__ import annotations

import __main__
import atexit

from config import (
    DEFAULT_MAIN_FLOOR_TEXTURE,
    DEFAULT_ROOM_TEXTURE,
    DEFAULT_TEXTURE_MODE,
    DEFAULT_SKY_COLOR,
    SKY_COLOR_PRESETS,
    TEXTURE_PRESETS,
)
from data import (
    fetch_scene_settings,
    monthly_kwh,
    update_room_color,
    update_room_texture,
    update_room_texture_mode,
    update_appliance_style,
    update_appliance_usage,
    update_scene_setting,
)
from ui_3d.data_builder import build_visualization_data
from ui_3d.features.details import (
    appliance_detail_text,
    appliance_info_text,
    focused_appliance_view as find_focused_appliance_view,
    room_detail_text,
)
from ui_3d.features.energy_charts import device_chart_height as chart_height_for_device
from ui_3d.features.persistence import (
    mark_room_layout_clean,
    persist_appliance_layout,
    persist_room_layout,
    save_appliance_view as save_appliance_layout_view,
    save_room_view as save_room_layout_view,
)
from ui_3d.features.styling import SceneStyler
from ui_3d.features.view_factory import SceneViewFactory
from ui_3d.floor_mesh import TEXTURE_MODES, make_room_floor_model, normalize_texture_mode
from ui_3d.hud import SceneHud
from ui_3d.lighting import SceneLightController
from ui_3d.scene_utils import parse_hex_color
from ui_3d.textures import set_entity_texture as apply_entity_texture
from ui_3d.utils.camera import SceneCameraController
from ui_3d.utils.entities import (
    any_dragging_entity,
    bind_drag_update,
    set_collision_enabled,
    set_hover_colors,
)
from ui_3d.utils.geometry import (
    build_scene_frame,
    room_at_position,
    update_scene_frame,
)


def run_3d_view() -> None:
    try:
        import ursina as ursina_module
        import numpy as np
        from ursina import (
            AmbientLight,
            DirectionalLight,
            Draggable,
            Entity,
            Mesh,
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
        from ursina.shaders import lit_with_shadows_shader, unlit_shader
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

    window.color = color.rgb32(
        *parse_hex_color(scene_settings.get("sky_color", DEFAULT_SKY_COLOR), DEFAULT_SKY_COLOR)
    )
    camera.fov = 60

    PointLight = getattr(ursina_module, "PointLight", DirectionalLight)
    shadow_shader = lit_with_shadows_shader
    no_shadow_shader = unlit_shader
    shadow_lit_entities = []
    hud = SceneHud(Entity, Text, camera, color)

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
        "#c4d2e2",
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
    texture_modes = TEXTURE_MODES
    sky_color_palette = SKY_COLOR_PRESETS
    failed_textures = set()

    def set_entity_texture(entity, value: str) -> None:
        apply_entity_texture(entity, value, load_texture, failed_textures)

    def room_floor_model(room: dict):
        return make_room_floor_model(room, Mesh)

    def enable_scene_lighting(entity) -> None:
        shadow_lit_entities.append(entity)
        entity.shader = shadow_shader
        entity.set_shader_input("shadow_color", color.rgba32(24, 28, 34, 115))

    scene_frame, scene_bounds = build_scene_frame(data)
    bars = []
    camera_controller = SceneCameraController(camera, scene_frame, scene_bounds)
    camera_state = camera_controller.state
    selected = {"kind": "room", "view": None}
    walk_focus = {"room_id": None}
    save_state = {"exiting": False}
    room_views = []
    appliance_views = []

    base = Entity(
        model="cube",
        position=(scene_frame["center_x"], -0.16, scene_frame["center_z"]),
        scale=(scene_frame["width"], 0.08, scene_frame["depth"]),
        color=color.rgb32(74, 89, 106),
        texture_scale=(
            max(1, round(scene_frame["width"])),
            max(1, round(scene_frame["depth"])),
        ),
        parent=scene,
    )
    enable_scene_lighting(base)
    set_entity_texture(base, scene_settings.get("main_floor_texture", DEFAULT_MAIN_FLOOR_TEXTURE))
    light_controller = SceneLightController(
        AmbientLight=AmbientLight,
        DirectionalLight=DirectionalLight,
        Draggable=Draggable,
        Entity=Entity,
        PointLight=PointLight,
        Vec3=Vec3,
        color=color,
        scene=scene,
        scene_frame=scene_frame,
        scene_settings=scene_settings,
        shadow_lit_entities=shadow_lit_entities,
        shadow_shader=shadow_shader,
        no_shadow_shader=no_shadow_shader,
    )
    styler = SceneStyler(
        color=color,
        window=window,
        base=base,
        scene_settings=scene_settings,
        scene_frame=scene_frame,
        max_device_kwh=max_device_kwh,
        set_entity_texture=set_entity_texture,
        room_floor_model=room_floor_model,
    )

    aim_camera = camera_controller.aim
    aim_camera()

    def device_chart_height(appliance: dict) -> float:
        return chart_height_for_device(np, appliance, max_device_kwh)

    def is_editing() -> bool:
        return camera_controller.is_editing()

    def select_room(item: dict) -> None:
        view = next(
            (view for view in room_views if view["data"]["room_id"] == item["room_id"]),
            None,
        )
        if view:
            apply_room_texture(view)
        selected["kind"] = "room"
        selected["view"] = item
        hud.set_detail(room_detail_text(item))

    def select_appliance(appliance: dict, room: dict) -> None:
        selected["kind"] = "appliance"
        selected["view"] = appliance
        hud.set_detail(appliance_detail_text(appliance, room))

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

    def update_walk_room_detail() -> None:
        room = room_at_position(data, camera_state["walk_x"], camera_state["walk_z"])
        room_id = room["room_id"] if room else None
        if walk_focus["room_id"] == room_id and selected["kind"] == "room":
            return
        walk_focus["room_id"] = room_id
        if room:
            select_room(room)

    def close_device_info() -> None:
        hud.close_device_info()

    def focused_appliance_view() -> dict | None:
        return find_focused_appliance_view(appliance_views, camera)

    def open_focused_device_info() -> None:
        view = focused_appliance_view()
        if not view:
            return
        select_appliance(view["data"], view["room"])
        hud.show_device_info(
            view["data"]["name"], appliance_info_text(view["data"], view["room"])
        )

    def update_inspect_prompt() -> None:
        if camera_state["mode"] != "walk" or hud.device_info_open():
            hud.update_inspect_prompt(None)
            return
        view = focused_appliance_view()
        hud.update_inspect_prompt(view["data"]["name"] if view else None)

    def select_light() -> None:
        selected["kind"] = "light"
        selected["view"] = light_controller.state
        hud.set_detail(light_controller.detail_text())

    def toggle_scene_light() -> None:
        light_controller.toggle()
        select_light()

    def adjust_light_height(delta: float) -> None:
        light_controller.adjust_height(delta)
        select_light()

    def save_before_process_exit() -> None:
        if save_state["exiting"]:
            return
        try:
            persist_all_layouts()
        finally:
            save_state["exiting"] = True

    def save_and_user_exit() -> None:
        save_before_process_exit()
        raise SystemExit

    app.userExit = save_and_user_exit
    atexit.register(save_before_process_exit)

    def room_overlap_area(room: dict) -> float:
        return room.overlap_area(data)

    def update_base_from_rooms() -> None:
        update_scene_frame(data, scene_frame, scene_bounds)
        base.position = (scene_frame["center_x"], -0.16, scene_frame["center_z"])
        base.scale = (scene_frame["width"], 0.08, scene_frame["depth"])
        camera_controller.update_after_frame_change()

    def save_room_view(view: dict) -> None:
        save_room_layout_view(view, room_overlap_area)

    def persist_all_layouts() -> None:
        for view in room_views:
            if getattr(view["floor"], "dragging", False):
                move_room_from_floor(view)
            if getattr(view["handle"], "dragging", False):
                resize_room_from_handle(view)
            room = view["data"]
            mark_room_layout_clean(view, room_overlap_area)
            persist_room_layout(room)

        for view in appliance_views:
            if getattr(view["entity"], "dragging", False):
                move_appliance_from_entity(view)
            if getattr(view["handle"], "dragging", False):
                resize_appliance_from_handle(view)
            if getattr(view["height_handle"], "dragging", False):
                resize_appliance_height_from_handle(view)
            save_appliance_layout_view(view)
        light_controller.persist_dragging()

    def quit_3d_view() -> None:
        if not save_state["exiting"]:
            persist_all_layouts()
            save_state["exiting"] = True
        application.quit()

    apply_appliance_style = styler.apply_appliance_style
    apply_room_color = styler.apply_room_color
    apply_room_texture = styler.apply_room_texture
    apply_main_floor_texture = styler.apply_main_floor_texture
    apply_sky_color = styler.apply_sky_color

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
        current = room.get("color", "#c4d2e2")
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
            normalize_texture_mode(room.get("floor_texture_mode")), texture_modes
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
            normalize_texture_mode(appliance.get("side_texture_mode")),
            texture_modes,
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
            normalize_texture_mode(scene_settings.get("main_floor_texture_mode")),
            texture_modes,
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
        appliance = view["data"]
        appliance.sync_view(view, is_editing())

    def sync_room_view(view: dict) -> None:
        room = view["data"]
        room.sync_view(view, room_floor_model=room_floor_model, editing=is_editing())
        update_base_from_rooms()
        apply_main_floor_texture()
        light_controller.apply()

    def set_room_chart_visible(view: dict, visible: bool) -> None:
        view["data"].set_chart_visible(view, visible)

    def set_appliance_chart_visible(view: dict, visible: bool) -> None:
        view["data"].chart.set_visible(view, visible)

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
        if room.move_from_floor_view(view, data):
            persist_room_layout(room)
        sync_room_view(view)
        refresh_selected_detail()

    def resize_room_from_handle(view: dict) -> None:
        room = view["data"]
        if room.resize_from_handle_view(view, data):
            persist_room_layout(room)
        sync_room_view(view)
        refresh_selected_detail()

    def move_appliance_from_entity(view: dict) -> None:
        appliance = view["data"]
        appliance.move_from_view(view)
        persist_appliance_layout(appliance)
        sync_appliance_view(view)
        refresh_selected_detail()

    def resize_appliance_from_handle(view: dict) -> None:
        appliance = view["data"]
        appliance.resize_from_handle_view(view)
        persist_appliance_layout(appliance)
        sync_appliance_view(view)
        refresh_selected_detail()

    def resize_appliance_height_from_handle(view: dict) -> None:
        appliance = view["data"]
        appliance.resize_height_from_handle_view(view)
        persist_appliance_layout(appliance)
        sync_appliance_view(view)
        refresh_selected_detail()

    def adjust_selected_appliance_height(delta: float) -> None:
        view = selected_appliance_view()
        if not view:
            return
        appliance = view["data"]
        appliance.adjust_height(delta)
        sync_appliance_view(view)
        save_appliance_layout_view(view)
        select_appliance(appliance, view["room"])

    def refresh_appliance_chart(view: dict) -> None:
        appliance = view["data"]
        target_height = device_chart_height(appliance)
        appliance.chart.refresh_height(view, target_height)
        sync_appliance_view(view)

    view_factory = SceneViewFactory(
        Draggable=Draggable,
        Entity=Entity,
        Mesh=Mesh,
        Text=Text,
        color=color,
        scene=scene,
        bars=bars,
        appliance_views=appliance_views,
        max_device_kwh=max_device_kwh,
        set_entity_texture=set_entity_texture,
        enable_scene_lighting=enable_scene_lighting,
        device_chart_height=device_chart_height,
        is_editing=is_editing,
        room_overlap_area=room_overlap_area,
        save_room_view=save_room_view,
        save_appliance_view=save_appliance_layout_view,
        bind_drag_update=bind_drag_update,
        move_room_from_floor=move_room_from_floor,
        resize_room_from_handle=resize_room_from_handle,
        move_appliance_from_entity=move_appliance_from_entity,
        resize_appliance_from_handle=resize_appliance_from_handle,
        resize_appliance_height_from_handle=resize_appliance_height_from_handle,
    )

    for index, item in enumerate(data):
        room_views.append(view_factory.create_room_view(item, float(normalized[index])))

    def animate_bars() -> None:
        index = 0
        for view in appliance_views:
            appliance = view["data"]
            appliance.chart.reset_animation_pose(view)
            base_y = appliance["height"] + 0.18
            for bar in view["bars"]:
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
        appliance.adjust_usage(monthly_kwh, power_delta, hours_delta)
        update_appliance_usage(
            appliance["id"], appliance["power_watts"], appliance["hours_per_day"]
        )
        refresh_energy_visuals()
        select_appliance(appliance, room)

    def any_dragging() -> bool:
        if light_controller.is_dragging():
            return True
        room_drag_entities = (
            entity
            for view in room_views
            for entity in (view["floor"], view["handle"])
        )
        appliance_drag_entities = (
            entity
            for view in appliance_views
            for entity in (view["entity"], view["handle"], view["height_handle"])
        )
        return any_dragging_entity(room_drag_entities) or any_dragging_entity(
            appliance_drag_entities
        )

    def set_edit_enabled(enabled: bool) -> None:
        was_editing = camera_state["mode"] == "edit"
        if was_editing and not enabled:
            persist_all_layouts()
        camera_controller.set_editing(enabled)
        hud.set_mode(enabled)
        mouse.locked = not enabled
        mouse.visible = enabled
        set_collision_enabled(bars, False)
        light_controller.set_edit_enabled(enabled)
        for view in room_views:
            view["data"].set_edit_enabled(view, enabled, camera_state["charts_visible"])
            apply_room_texture(view)
            sync_room_view(view)
        for view in appliance_views:
            view["data"].set_edit_enabled(view, enabled, camera_state["charts_visible"])
            apply_appliance_style(view)
            sync_appliance_view(view)
        aim_camera()
        close_device_info()

    def adjust_selected_height(delta: float) -> None:
        if selected["kind"] == "light":
            adjust_light_height(delta)
        else:
            adjust_selected_appliance_height(delta)

    def raise_selected_height() -> None:
        adjust_selected_height(0.15 if selected["kind"] == "light" else 0.10)

    def lower_selected_height() -> None:
        adjust_selected_height(-0.15 if selected["kind"] == "light" else -0.10)

    def control_map(*bindings) -> dict[str, object]:
        actions = {}
        for keys, action in bindings:
            for key in keys:
                actions[key] = action
        return actions

    def normalize_control_key(key: str) -> str | None:
        key = key.lower()
        if key == "l up":
            camera_state["light_key_down"] = False
            return None
        return "l" if key == "l down" else key

    def toggle_light_once() -> None:
        if camera_state["light_key_down"]:
            return
        camera_state["light_key_down"] = True
        toggle_scene_light()

    def toggle_charts() -> None:
        camera_state["charts_visible"] = not camera_state["charts_visible"]
        restore_all_charts()

    def toggle_device_info() -> None:
        if hud.device_info_open():
            close_device_info()
        else:
            open_focused_device_info()

    def close_or_quit() -> None:
        if hud.device_info_open():
            close_device_info()
        else:
            quit_3d_view()

    def select_hovered_entity() -> None:
        hovered = mouse.hovered_entity
        if not hovered:
            return
        selected_room = getattr(hovered, "room_data", None)
        selected_appliance = getattr(hovered, "appliance_data", None)
        edit_type = getattr(hovered, "edit_type", "")
        if edit_type.startswith("light"):
            select_light()
        elif edit_type.startswith("appliance") and selected_appliance and selected_room:
            select_appliance(selected_appliance, selected_room)
        elif selected_room:
            hovered.color = getattr(hovered, "pressed_color", hovered.color)
            select_room(selected_room)

    global_key_actions = control_map(
        (("?", "f1"), hud.toggle_help),
        (("l",), toggle_light_once),
        (("r",), animate_bars),
        (("scroll up",), lambda: camera_controller.zoom(-1.0)),
        (("scroll down",), lambda: camera_controller.zoom(1.0)),
        (("i",), lambda: adjust_selected_appliance_usage(power_delta=10.0)),
        (("k",), lambda: adjust_selected_appliance_usage(power_delta=-10.0)),
        (("u",), lambda: adjust_selected_appliance_usage(hours_delta=0.5)),
        (("j",), lambda: adjust_selected_appliance_usage(hours_delta=-0.5)),
        (("left mouse down",), select_hovered_entity),
        (("escape",), close_or_quit),
    )
    edit_key_actions = control_map(
        (("c",), cycle_selected_room_color),
        (("t",), cycle_selected_room_texture),
        (("f",), cycle_selected_appliance_color),
        (("g",), cycle_selected_appliance_texture),
        (("y",), cycle_selected_room_texture_mode),
        (("n",), cycle_selected_appliance_texture_mode),
        (("b",), cycle_main_floor_texture),
        (("m",), cycle_main_floor_texture_mode),
        (("v",), cycle_sky_color),
        (("page up", "+", "="), raise_selected_height),
        (("page down", "-", "_"), lower_selected_height),
    )
    walk_key_actions = control_map(
        (("h",), toggle_charts),
        (("e",), toggle_device_info),
        (("escape",), close_or_quit),
    )

    def input(key: str) -> None:
        key = normalize_control_key(key)
        if key is None:
            return
        is_editing = camera_state["mode"] == "edit"
        if key == "tab" and not any_dragging():
            set_edit_enabled(not is_editing)
            return
        mode_actions = edit_key_actions if is_editing else walk_key_actions
        action = mode_actions.get(key) or global_key_actions.get(key)
        if action:
            action()

    def update() -> None:
        dragging = any_dragging()
        if held_keys["l"] and not camera_state["light_key_down"]:
            camera_state["light_key_down"] = True
            toggle_scene_light()
        elif not held_keys["l"]:
            camera_state["light_key_down"] = False

        if camera_state["mode"] == "walk":
            camera_controller.update_walk(held_keys, mouse, time.dt)
            update_walk_room_detail()
            update_inspect_prompt()
            return

        update_inspect_prompt()

        if light_controller.sync_dragging() and selected["kind"] == "light":
            select_light()

        if not dragging:
            camera_controller.update_edit_pan(held_keys, time.dt)

        hovered = mouse.hovered_entity
        light_controller.update_hover(hovered)
        set_hover_colors(bars, hovered)
        for view in room_views:
            set_hover_colors((view["floor"], view["handle"]), hovered)
        for view in appliance_views:
            set_hover_colors(
                (view["entity"], view["handle"], view["height_handle"]), hovered
            )

    __main__.input = input
    __main__.update = update
    set_edit_enabled(False)
    animate_bars()
    select_room(data[0])
    app.run()
