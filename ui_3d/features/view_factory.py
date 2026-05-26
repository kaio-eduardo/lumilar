from __future__ import annotations

from config import DEFAULT_ROOM_TEXTURE
from ui_3d.utils.appearance import (
    appliance_color,
    appliance_name_scale,
    brighten,
    heat_color,
    room_floor_color,
    room_name_scale,
)
from ui_3d.utils.entities import make_draggable
from ui_3d.floor_mesh import make_room_floor_model


class SceneViewFactory:
    def __init__(
        self,
        *,
        Draggable,
        Entity,
        Mesh,
        Text,
        color,
        scene,
        bars: list,
        appliance_views: list,
        max_device_kwh: float,
        set_entity_texture,
        enable_scene_lighting,
        is_editing,
        room_overlap_area,
        save_room_view,
        save_appliance_view,
        bind_drag_update,
        move_room_from_floor,
        resize_room_from_handle,
        move_appliance_from_entity,
        resize_appliance_from_handle,
        resize_appliance_height_from_handle,
    ) -> None:
        self.Draggable = Draggable
        self.Entity = Entity
        self.Mesh = Mesh
        self.Text = Text
        self.color = color
        self.scene = scene
        self.bars = bars
        self.appliance_views = appliance_views
        self.max_device_kwh = max_device_kwh
        self.set_entity_texture = set_entity_texture
        self.enable_scene_lighting = enable_scene_lighting
        self.is_editing = is_editing
        self.room_overlap_area = room_overlap_area
        self.save_room_view = save_room_view
        self.save_appliance_view = save_appliance_view
        self.bind_drag_update = bind_drag_update
        self.move_room_from_floor = move_room_from_floor
        self.resize_room_from_handle = resize_room_from_handle
        self.move_appliance_from_entity = move_appliance_from_entity
        self.resize_appliance_from_handle = resize_appliance_from_handle
        self.resize_appliance_height_from_handle = resize_appliance_height_from_handle

    def room_floor_model(self, room: dict):
        return make_room_floor_model(room, self.Mesh)

    def create_room_view(self, room: dict, target_height: float) -> dict:
        x = room["x"]
        z = room["z"]
        floor_color = room_floor_color(self.color, room)
        floor = make_draggable(
            self.Draggable,
            model=self.room_floor_model(room),
            position=(x, -0.05, z),
            scale=(room["width"], 0.1, room["depth"]),
            color=floor_color,
            texture_scale=(1, 1),
            double_sided=True,
            collider="box",
            parent=self.scene,
            plane_direction=(0, 1, 0),
            lock=(0, 1, 0),
            step=(0.05, 0, 0.05),
            hover_color=brighten(self.color, floor_color),
            edit_type="room",
            room_data=room,
        )
        self.enable_scene_lighting(floor)
        self.set_entity_texture(floor, room.get("floor_texture", DEFAULT_ROOM_TEXTURE))

        room_label = self.Text(
            text=room["room_name"],
            position=(x, 0.12, z),
            rotation=(90, 0, 0),
            origin=(0, 0),
            scale=room_name_scale(room, self.is_editing()),
            color=self.color.rgb32(22, 32, 44),
            always_on_top=True,
            render_queue=1,
            parent=self.scene,
        )
        top_label = self.Text(
            text=room["top_appliance"],
            position=(x, target_height + 0.45, z),
            origin=(0, 0),
            scale=1.08,
            color=self.color.rgb32(255, 255, 255),
            billboard=True,
            enabled=False,
            parent=self.scene,
        )
        kwh_label = self.Text(
            text=f"{room['monthly_kwh']:.1f} kWh",
            position=(x, target_height + 0.12, z),
            origin=(0, 0),
            scale=0.92,
            color=self.color.rgb32(226, 235, 246),
            billboard=True,
            enabled=False,
            parent=self.scene,
        )
        room_handle = make_draggable(
            self.Draggable,
            model="cube",
            position=(x + room["width"] / 2, 0.16, z + room["depth"] / 2),
            scale=(0.24, 0.24, 0.24),
            color=self.color.rgb32(39, 136, 207),
            collider="box",
            parent=self.scene,
            plane_direction=(0, 1, 0),
            lock=(0, 1, 0),
            step=(0.05, 0, 0.05),
            hover_color=self.color.rgb32(112, 199, 255),
            edit_type="room_size",
            room_data=room,
        )
        view = {
            "data": room,
            "floor": floor,
            "handle": room_handle,
            "room_label": room_label,
            "top_label": top_label,
            "kwh_label": kwh_label,
            "bars": [],
            "height": target_height,
            "appliance_views": [],
            "last_good": room.capture_layout(),
            "last_overlap": self.room_overlap_area(room),
            "resize_anchor": None,
        }
        if hasattr(room, "register_view"):
            room.register_view(view)
        floor.drop = lambda view=view: self.save_room_view(view)
        room_handle.drop = lambda view=view: self.save_room_view(view)
        self.bind_drag_update(floor, self.move_room_from_floor, view)
        self.bind_drag_update(room_handle, self.resize_room_from_handle, view)
        view["appliance_views"] = [
            self.create_appliance_view(appliance, room)
            for appliance in room["appliance_items"]
        ]
        return view

    def create_appliance_view(self, appliance: dict, room: dict) -> dict:
        world_x = room["x"] + appliance["x"]
        world_z = room["z"] + appliance["z"]
        usage_ratio = (
            0 if self.max_device_kwh == 0 else appliance["monthly_kwh"] / self.max_device_kwh
        )
        device_color = appliance_color(
            self.color, appliance, heat_color(self.color, usage_ratio)
        )
        target_height = appliance.chart.height
        entity = make_draggable(
            self.Draggable,
            model="cube",
            position=(world_x, appliance["height"] / 2, world_z),
            scale=(appliance["width"], appliance["height"], appliance["depth"]),
            color=device_color,
            collider="box",
            parent=self.scene,
            plane_direction=(0, 1, 0),
            lock=(0, 1, 0),
            step=(0.05, 0, 0.05),
            default_color=device_color,
            hover_color=brighten(self.color, device_color, 38),
            edit_type="appliance",
            room_data=room,
            appliance_data=appliance,
        )
        self.enable_scene_lighting(entity)
        self.set_entity_texture(entity, appliance.get("side_texture", ""))

        handle = make_draggable(
            self.Draggable,
            model="cube",
            position=(
                world_x + appliance["width"] / 2,
                appliance["height"] + 0.10,
                world_z + appliance["depth"] / 2,
            ),
            scale=(0.18, 0.18, 0.18),
            color=self.color.rgb32(245, 247, 250),
            collider="box",
            parent=self.scene,
            plane_direction=(0, 1, 0),
            lock=(0, 1, 0),
            step=(0.05, 0, 0.05),
            hover_color=self.color.rgb32(105, 195, 255),
            edit_type="appliance_size",
            room_data=room,
            appliance_data=appliance,
        )
        height_handle = make_draggable(
            self.Draggable,
            model="cube",
            position=(world_x, appliance["height"] + 0.24, world_z),
            scale=(0.22, 0.22, 0.22),
            color=self.color.rgb32(255, 214, 102),
            collider="box",
            parent=self.scene,
            plane_direction=(0, 0, 1),
            lock=(1, 0, 1),
            step=(0, 0.05, 0),
            hover_color=self.color.rgb32(255, 235, 155),
            edit_type="appliance_height",
            room_data=room,
            appliance_data=appliance,
        )
        chart_width, chart_depth = appliance.chart.footprint()
        chart_base = self.Entity(
            model="cube",
            position=(world_x, appliance["height"] + 0.115, world_z),
            scale=(chart_width * 1.18, 0.055, chart_depth * 1.18),
            color=self.color.rgba32(12, 18, 28, 210),
            parent=self.scene,
        )
        chart_axis = self.Entity(
            model="cube",
            position=(
                world_x + chart_width / 2 + 0.055,
                appliance["height"] + 0.18 + target_height / 2,
                world_z + chart_depth / 2 + 0.055,
            ),
            scale=(0.035, max(0.25, target_height), 0.035),
            color=self.color.rgba32(232, 239, 248, 175),
            parent=self.scene,
        )
        appliance_bars = self._create_appliance_bars(
            appliance, room, world_x, world_z, usage_ratio, target_height, chart_width, chart_depth
        )
        value_panel = self.Entity(
            model="quad",
            position=(world_x, appliance["height"] + 0.18 + target_height + 0.48, world_z),
            scale=(1.72, 0.66),
            color=self.color.rgba32(255, 255, 255, 255),
            billboard=True,
            always_on_top=True,
            render_queue=0,
            parent=self.scene,
        )
        kwh_label = self.Text(
            text=appliance.chart.value_text(),
            position=(world_x, appliance["height"] + 0.18 + target_height + 0.48, world_z),
            origin=(0, 0),
            scale=1.74 if not self.is_editing() else 1.88,
            color=appliance.chart.text_color(self.color, self.max_device_kwh),
            billboard=True,
            always_on_top=True,
            render_queue=10,
            parent=self.scene,
        )
        name_panel = self.Entity(
            model="quad",
            position=(world_x, appliance["height"] + 0.34, world_z),
            scale=(max(0.76, min(1.60, len(appliance["name"]) * 0.095)), 0.34),
            color=self.color.rgba32(255, 255, 255, 255),
            billboard=True,
            always_on_top=True,
            render_queue=0,
            parent=self.scene,
        )
        label = self.Text(
            text=appliance["name"],
            position=(world_x, appliance["height"] + 0.31, world_z),
            origin=(0, 0),
            scale=appliance_name_scale(appliance, self.is_editing()) * 1.08,
            color=self.color.rgb32(0, 0, 0),
            billboard=True,
            always_on_top=True,
            render_queue=10,
            parent=self.scene,
        )
        view = {
            "data": appliance,
            "room": room,
            "entity": entity,
            "handle": handle,
            "height_handle": height_handle,
            "label": label,
            "name_panel": name_panel,
            "kwh_label": kwh_label,
            "value_panel": value_panel,
            "chart_base": chart_base,
            "chart_axis": chart_axis,
            "bars": appliance_bars,
            "height": target_height,
        }
        if hasattr(appliance, "register_view"):
            appliance.register_view(view)
        entity.appliance_view = view
        handle.appliance_view = view
        height_handle.appliance_view = view
        entity.drop = lambda view=view: self.save_appliance_view(view)
        handle.drop = lambda view=view: self.save_appliance_view(view)
        height_handle.drop = lambda view=view: self.save_appliance_view(view)
        self.bind_drag_update(entity, self.move_appliance_from_entity, view)
        self.bind_drag_update(handle, self.resize_appliance_from_handle, view)
        self.bind_drag_update(
            height_handle, self.resize_appliance_height_from_handle, view
        )
        self.appliance_views.append(view)
        return view

    def _create_appliance_bars(
        self,
        appliance: dict,
        room: dict,
        world_x: float,
        world_z: float,
        usage_ratio: float,
        target_height: float,
        chart_width: float,
        chart_depth: float,
    ) -> list:
        segment_height = appliance.chart.segment_height(target_height)
        appliance_bars = []
        for segment in range(appliance.chart.segment_count):
            segment_ratio = segment / max(1, appliance.chart.segment_count - 1)
            heat = min(1.0, usage_ratio * 0.65 + segment_ratio * 0.35)
            red, green, blue = heat_color(self.color, heat).rgb32
            segment_color = self.color.rgba32(red, green, blue, 210)
            segment_y = (segment + 0.5) * (segment_height + appliance.chart.segment_gap)
            bar = self.Entity(
                model="cube",
                position=(world_x, appliance["height"] + 0.18 + segment_y, world_z),
                scale=(chart_width, segment_height, chart_depth),
                color=segment_color,
                collider="box",
                parent=self.scene,
            )
            self.enable_scene_lighting(bar)
            bar.target_height = segment_height
            bar.target_y = segment_y
            bar.default_color = segment_color
            bar.hover_color = brighten(self.color, segment_color)
            bar.pressed_color = self.color.rgb32(255, 255, 255)
            bar.room_data = room
            bar.appliance_data = appliance
            bar.chart_data = appliance.chart
            self.bars.append(bar)
            appliance_bars.append(bar)
        return appliance_bars
