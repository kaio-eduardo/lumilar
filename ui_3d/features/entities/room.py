from __future__ import annotations

from data import consumption_color_name
from ui_3d.features.entities.appliance import ApplianceEntity
from ui_3d.features.entities.shared import BaseEntity
from ui_3d.floor_mesh import normalize_texture_mode
from ui_3d.utils.appearance import room_name_scale
from ui_3d.utils.geometry import (
    RoomState,
    capture_room_state,
    clamp_room_move,
    clamp_room_resize,
    restore_room_state,
    room_overlap_area,
    room_overlaps_other,
)


class RoomEntity(BaseEntity):
    entity_type = "room"
    id_key = "room_id"

    def __init__(self, data: dict) -> None:
        super().__init__(data)
        self.appliance_entities: list[ApplianceEntity] = []
        self.data["appliance_items"] = [
            self.register_appliance(appliance)
            for appliance in self.data.get("appliance_items", [])
        ]

    def register_appliance(self, appliance: ApplianceEntity | dict) -> ApplianceEntity:
        if isinstance(appliance, ApplianceEntity):
            appliance.register_room(self)
        else:
            appliance = ApplianceEntity(appliance, self)
        self.appliance_entities.append(appliance)
        return appliance

    def capture_layout(self) -> RoomState:
        return capture_room_state(self)

    def restore_layout(self, state: RoomState) -> None:
        restore_room_state(self, state)

    def overlap_area(self, rooms: list[dict]) -> float:
        return room_overlap_area(self, rooms)

    def overlaps_other(self, rooms: list[dict]) -> bool:
        return room_overlaps_other(self, rooms)

    def detail_text(self) -> str:
        appliance_lines = self["appliances"] or ["Sem eletrodomesticos cadastrados."]
        self["floor_texture_mode"] = normalize_texture_mode(
            self.get("floor_texture_mode")
        )
        return (
            f"{self['room_name']}\n"
            f"Total: {self['monthly_kwh']:.1f} kWh/mes\n"
            f"Nivel: {consumption_color_name(self['monthly_kwh'])}\n"
            f"Aparelhos: {len(self['appliance_items'])}\n"
            f"Pos: X {self['x']:.2f}, Z {self['z']:.2f}\n"
            f"Tamanho: {self['width']:.2f} x {self['depth']:.2f} m\n\n"
            f"Cor: {self.get('color', '#c4d2e2')}\n"
            f"Textura: {self.get('floor_texture') or 'sem textura'}\n"
            f"Modo textura: {self['floor_texture_mode']}\n\n"
            + "\n".join(appliance_lines[:8])
        )

    def move_to(
        self, requested_x: float, requested_z: float, rooms: list[dict], previous_state
    ) -> tuple[float, float]:
        self["x"], self["z"] = clamp_room_move(
            self, rooms, requested_x, requested_z, previous_state
        )
        return self["x"], self["z"]

    def resize_from_anchor(
        self,
        anchor_x: float,
        anchor_z: float,
        requested_width: float,
        requested_depth: float,
        rooms: list[dict],
        previous_state,
    ) -> tuple[float, float]:
        width, depth = clamp_room_resize(
            self,
            rooms,
            anchor_x,
            anchor_z,
            requested_width,
            requested_depth,
            previous_state,
        )
        self["x"] = anchor_x + width / 2
        self["z"] = anchor_z + depth / 2
        self["width"] = width
        self["depth"] = depth
        return width, depth

    def commit_layout_or_restore(self, view: dict, rooms: list[dict]) -> bool:
        if self.overlaps_other(rooms):
            self.restore_layout(view["last_good"])
            return False
        view["last_good"] = self.capture_layout()
        view["last_overlap"] = 0.0
        return True

    def move_from_floor_view(self, view: dict, rooms: list[dict]) -> bool:
        floor = view["floor"]
        self.move_to(floor.x, floor.z, rooms, view["last_good"])
        return self.commit_layout_or_restore(view, rooms)

    def resize_from_handle_view(self, view: dict, rooms: list[dict]) -> bool:
        handle = view["handle"]
        if view["resize_anchor"] is None:
            view["resize_anchor"] = (
                self["x"] - self["width"] / 2,
                self["z"] - self["depth"] / 2,
            )
        opposite_x, opposite_z = view["resize_anchor"]
        self.resize_from_anchor(
            opposite_x,
            opposite_z,
            handle.x - opposite_x,
            handle.z - opposite_z,
            rooms,
            view["last_good"],
        )
        return self.commit_layout_or_restore(view, rooms)

    def sync_view(
        self,
        view: dict | None = None,
        *,
        room_floor_model=None,
        editing: bool = False,
    ) -> None:
        view = view or self.view
        if view is None:
            return
        floor = view["floor"]
        floor.position = (self["x"], -0.05, self["z"])
        floor.scale = (self["width"], 0.1, self["depth"])
        self["floor_texture_mode"] = normalize_texture_mode(
            self.get("floor_texture_mode")
        )
        if room_floor_model is not None:
            floor.model = room_floor_model(self)
        floor.double_sided = True
        floor.texture_scale = (1, 1)
        view["handle"].position = (
            self["x"] + self["width"] / 2,
            0.16,
            self["z"] + self["depth"] / 2,
        )
        view["room_label"].position = (self["x"], 0.12, self["z"])
        view["room_label"].scale = room_name_scale(self, editing)
        view["top_label"].position = (self["x"], view["height"] + 0.45, self["z"])
        view["kwh_label"].position = (self["x"], view["height"] + 0.12, self["z"])
        for appliance_view in view["appliance_views"]:
            appliance_view["data"].sync_view(appliance_view, editing)

    def set_chart_visible(self, view: dict | None = None, visible: bool = True) -> None:
        view = view or self.view
        if view is None:
            return
        view["top_label"].enabled = False
        view["kwh_label"].enabled = False

    def set_edit_enabled(self, view: dict | None, enabled: bool, charts_visible: bool) -> None:
        view = view or self.view
        if view is None:
            return
        self.set_view_nodes_collision(view, ("floor",), enabled)
        self.set_view_nodes_interaction(view, ("handle",), enabled)
        self.set_chart_visible(view, (not enabled) and charts_visible)
