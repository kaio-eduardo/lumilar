from __future__ import annotations

from config import DEFAULT_MAIN_FLOOR_TEXTURE, DEFAULT_ROOM_TEXTURE, DEFAULT_SKY_COLOR
from ui_3d.floor_mesh import normalize_texture_mode
from ui_3d.utils.scene_utils import parse_hex_color, texture_scale_for_mode
from ui_3d.utils.appearance import appliance_color, brighten, heat_color, room_floor_color


class SceneStyler:
    def __init__(
        self,
        *,
        color,
        window,
        base,
        scene_settings: dict,
        scene_frame: dict,
        max_device_kwh: float,
        set_entity_texture,
        room_floor_model,
    ) -> None:
        self.color = color
        self.window = window
        self.base = base
        self.scene_settings = scene_settings
        self.scene_frame = scene_frame
        self.max_device_kwh = max_device_kwh
        self.set_entity_texture = set_entity_texture
        self.room_floor_model = room_floor_model

    def apply_appliance_style(self, view: dict) -> None:
        appliance = view["data"]
        usage_ratio = (
            0 if self.max_device_kwh == 0 else appliance["monthly_kwh"] / self.max_device_kwh
        )
        usage_color = heat_color(self.color, usage_ratio)
        entity = view["entity"]
        entity.default_color = appliance_color(self.color, appliance, usage_color)
        entity.hover_color = brighten(self.color, entity.default_color, 38)
        entity.color = entity.default_color
        self.set_entity_texture(entity, appliance.get("side_texture", ""))
        appliance["side_texture_mode"] = normalize_texture_mode(
            appliance.get("side_texture_mode")
        )
        entity.texture_scale = texture_scale_for_mode(
            appliance["side_texture_mode"],
            (
                max(1, round(appliance["width"] * 2)),
                max(1, round(appliance["height"] * 2)),
            ),
        )

    def apply_room_color(self, view: dict) -> None:
        floor = view["floor"]
        floor.default_color = room_floor_color(self.color, view["data"])
        floor.hover_color = brighten(self.color, floor.default_color)
        floor.color = floor.default_color

    def apply_room_texture(self, view: dict) -> None:
        room = view["data"]
        floor = view["floor"]
        room["floor_texture_mode"] = normalize_texture_mode(
            room.get("floor_texture_mode")
        )
        floor.model = self.room_floor_model(room)
        floor.double_sided = True
        self.set_entity_texture(floor, room.get("floor_texture", DEFAULT_ROOM_TEXTURE))
        floor.texture_scale = (1, 1)

    def apply_main_floor_texture(self) -> None:
        self.set_entity_texture(
            self.base,
            self.scene_settings.get("main_floor_texture", DEFAULT_MAIN_FLOOR_TEXTURE),
        )
        self.scene_settings["main_floor_texture_mode"] = normalize_texture_mode(
            self.scene_settings.get("main_floor_texture_mode")
        )
        self.base.texture_scale = texture_scale_for_mode(
            self.scene_settings["main_floor_texture_mode"],
            (
                max(1, round(self.scene_frame["width"])),
                max(1, round(self.scene_frame["depth"])),
            ),
        )

    def apply_sky_color(self) -> None:
        self.window.color = self.color.rgb32(
            *parse_hex_color(
                self.scene_settings.get("sky_color", DEFAULT_SKY_COLOR),
                DEFAULT_SKY_COLOR,
            )
        )
