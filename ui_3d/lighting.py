from __future__ import annotations

from config import (
    DEFAULT_LIGHT_ENABLED,
    DEFAULT_LIGHT_X,
    DEFAULT_LIGHT_Y,
    DEFAULT_LIGHT_Z,
)
from data import update_scene_setting
from ui_3d.utils.scene_utils import clamp_value


def apply_light_mode(
    *,
    light_enabled: bool,
    ambient_light,
    ambient_with_shadows,
    ambient_without_shadows,
    source_light,
    sun,
    direct_light_color,
    disabled_light_color,
    shadow_lit_entities: list,
    shadow_shader,
    no_shadow_shader,
) -> None:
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
    for lit_entity in shadow_lit_entities:
        lit_entity.shader = shadow_shader if light_enabled else no_shadow_shader


class SceneLightController:
    height_handle_offset = 0.62

    def __init__(
        self,
        *,
        AmbientLight,
        DirectionalLight,
        Draggable,
        Entity,
        PointLight,
        Vec3,
        color,
        scene,
        scene_frame: dict,
        scene_settings: dict,
        shadow_lit_entities: list,
        shadow_shader,
        no_shadow_shader,
    ) -> None:
        self.Vec3 = Vec3
        self.color = color
        self.scene_frame = scene_frame
        self.shadow_lit_entities = shadow_lit_entities
        self.shadow_shader = shadow_shader
        self.no_shadow_shader = no_shadow_shader

        self.ambient_light = AmbientLight(color=color.rgba32(92, 98, 108, 255))
        self.sun = DirectionalLight(shadow_map_resolution=(2048, 2048), shadows=True)
        self.source_light = PointLight()
        self.source_light.parent = scene
        self.source_light.color = color.rgba32(255, 244, 216, 255)

        self.ambient_with_shadows = color.rgba32(92, 98, 108, 255)
        self.ambient_without_shadows = color.rgba32(205, 205, 198, 255)
        self.direct_light_color = color.rgba32(255, 244, 216, 255)
        self.disabled_light_color = color.rgba32(0, 0, 0, 0)
        self.state = {
            "enabled": scene_settings.get("light_enabled", DEFAULT_LIGHT_ENABLED) != "0",
            "x": self._setting_float(scene_settings, "light_x", DEFAULT_LIGHT_X),
            "y": self._setting_float(scene_settings, "light_y", DEFAULT_LIGHT_Y),
            "z": self._setting_float(scene_settings, "light_z", DEFAULT_LIGHT_Z),
        }

        self.marker = Draggable(
            model="sphere",
            position=(self.state["x"], self.state["y"], self.state["z"]),
            scale=(0.34, 0.34, 0.34),
            color=color.rgb32(255, 224, 105),
            collider="sphere",
            parent=scene,
            plane_direction=(0, 1, 0),
            lock=(0, 1, 0),
            step=(0.05, 0, 0.05),
            enabled=False,
        )
        self.marker.default_color = color.rgb32(255, 224, 105)
        self.marker.hover_color = color.rgb32(255, 243, 165)
        self.marker.disabled_color = color.rgb32(120, 120, 120)
        self.marker.edit_type = "light_source"

        self.height_handle = Draggable(
            model="cube",
            position=(
                self.state["x"] + self.height_handle_offset,
                self.state["y"] + 0.35,
                self.state["z"] + self.height_handle_offset,
            ),
            scale=(0.18, 0.18, 0.18),
            color=color.rgb32(255, 244, 170),
            collider="box",
            parent=scene,
            plane_direction=(0, 0, 1),
            lock=(1, 0, 1),
            step=(0, 0.10, 0),
            enabled=False,
        )
        self.height_handle.default_color = color.rgb32(255, 244, 170)
        self.height_handle.hover_color = color.rgb32(255, 255, 220)
        self.height_handle.edit_type = "light_height"

        self.shadow_bounds_box = Entity(
            model="cube",
            position=(scene_frame["center_x"], 2.2, scene_frame["center_z"]),
            scale=(scene_frame["width"] + 2.0, 5.0, scene_frame["depth"] + 2.0),
            visible=False,
            parent=scene,
        )
        self.marker.drop = self.persist
        self.height_handle.drop = self.persist
        self.apply()

    def _setting_float(self, settings: dict, key: str, fallback: str) -> float:
        try:
            return float(settings.get(key, fallback))
        except (TypeError, ValueError):
            return float(fallback)

    def bounds(self) -> tuple[float, float, float, float]:
        reach = max(self.scene_frame["width"], self.scene_frame["depth"])
        return (
            self.scene_frame["center_x"] - reach,
            self.scene_frame["center_x"] + reach,
            self.scene_frame["center_z"] - reach,
            self.scene_frame["center_z"] + reach,
        )

    def apply(self) -> None:
        min_x, max_x, min_z, max_z = self.bounds()
        self.state["x"] = clamp_value(self.state["x"], min_x, max_x)
        self.state["z"] = clamp_value(self.state["z"], min_z, max_z)
        self.state["y"] = clamp_value(self.state["y"], 0.6, 8.0)
        light_enabled = self.state["enabled"]
        apply_light_mode(
            light_enabled=light_enabled,
            ambient_light=self.ambient_light,
            ambient_with_shadows=self.ambient_with_shadows,
            ambient_without_shadows=self.ambient_without_shadows,
            source_light=self.source_light,
            sun=self.sun,
            direct_light_color=self.direct_light_color,
            disabled_light_color=self.disabled_light_color,
            shadow_lit_entities=self.shadow_lit_entities,
            shadow_shader=self.shadow_shader,
            no_shadow_shader=self.no_shadow_shader,
        )
        self.source_light.position = (
            self.state["x"],
            self.state["y"],
            self.state["z"],
        )
        self.sun.position = self.source_light.position
        self.marker.position = self.source_light.position
        self.height_handle.position = (
            self.state["x"] + self.height_handle_offset,
            self.state["y"] + 0.35,
            self.state["z"] + self.height_handle_offset,
        )
        self.marker.color = (
            self.marker.default_color if light_enabled else self.marker.disabled_color
        )
        target_x = self.scene_frame["center_x"]
        target_z = self.scene_frame["center_z"]
        self.shadow_bounds_box.position = (target_x, 2.2, target_z)
        self.shadow_bounds_box.scale = (
            self.scene_frame["width"] + 2.0,
            5.0,
            self.scene_frame["depth"] + 2.0,
        )
        self.sun.look_at(self.Vec3(target_x, 0, target_z))
        if light_enabled:
            self.sun.update_bounds(self.shadow_bounds_box)

    def persist(self) -> None:
        update_scene_setting("light_enabled", "1" if self.state["enabled"] else "0")
        update_scene_setting("light_x", f"{self.state['x']:.3f}")
        update_scene_setting("light_y", f"{self.state['y']:.3f}")
        update_scene_setting("light_z", f"{self.state['z']:.3f}")

    def set_edit_enabled(self, enabled: bool) -> None:
        self.marker.enabled = enabled
        self.marker.collision = enabled
        self.height_handle.enabled = enabled
        self.height_handle.collision = enabled
        self.apply()

    def move_from_marker(self) -> None:
        self.state["x"] = self.marker.x
        self.state["z"] = self.marker.z
        self.apply()

    def resize_from_handle(self) -> None:
        self.state["y"] = self.height_handle.y - 0.35
        self.apply()

    def sync_dragging(self) -> bool:
        changed = False
        if self.marker.dragging:
            self.move_from_marker()
            changed = True
        if self.height_handle.dragging:
            self.resize_from_handle()
            changed = True
        return changed

    def persist_dragging(self) -> None:
        self.sync_dragging()
        self.persist()

    def is_dragging(self) -> bool:
        return bool(self.marker.dragging or self.height_handle.dragging)

    def toggle(self) -> None:
        self.state["enabled"] = not self.state["enabled"]
        self.apply()
        self.persist()

    def adjust_height(self, delta: float) -> None:
        self.state["y"] = clamp_value(self.state["y"] + delta, 0.6, 8.0)
        self.apply()
        self.persist()

    def update_hover(self, hovered_entity) -> None:
        if not self.marker.enabled:
            return
        if self.state["enabled"]:
            self.marker.color = (
                self.marker.hover_color
                if hovered_entity == self.marker
                else self.marker.default_color
            )
        else:
            self.marker.color = self.marker.disabled_color
        self.height_handle.color = (
            self.height_handle.hover_color
            if hovered_entity == self.height_handle
            else self.height_handle.default_color
        )

    def detail_text(self) -> str:
        return (
            "Luz da cena\n"
            f"Estado: {'ligada' if self.state['enabled'] else 'desligada'}\n"
            f"Origem: X {self.state['x']:.2f}, Y {self.state['y']:.2f}, Z {self.state['z']:.2f}\n"
            "Arraste a esfera para X/Z e o cubo deslocado para altura."
        )
