from __future__ import annotations

from typing import TYPE_CHECKING

from config import MAX_APPLIANCE_HEIGHT, MAX_APPLIANCE_SIZE, MIN_APPLIANCE_SIZE
from ui_3d.features.entities.chart import ChartEntity
from ui_3d.features.entities.shared import BaseEntity
from ui_3d.scene_utils import clamp_value
from ui_3d.utils.geometry import clamp_appliance_to_room

if TYPE_CHECKING:
    from ui_3d.features.entities.room import RoomEntity


class ApplianceEntity(BaseEntity):
    entity_type = "appliance"
    id_key = "id"

    def __init__(self, data: dict, room: RoomEntity | None = None) -> None:
        super().__init__(data)
        self.room = room
        self.chart = ChartEntity(self)

    def register_room(self, room: RoomEntity) -> None:
        self.room = room

    def register_view(self, view: dict) -> dict:
        super().register_view(view)
        self.chart.register_view(view)
        return view

    def world_position(self) -> tuple[float, float]:
        if self.room is None:
            return self["x"], self["z"]
        return self.room["x"] + self["x"], self.room["z"] + self["z"]

    def clamp_to_room(self, room: RoomEntity | dict | None = None) -> None:
        target_room = room or self.room
        if target_room is not None:
            clamp_appliance_to_room(self, target_room)

    def move_to_world(self, world_x: float, world_z: float) -> None:
        if self.room is None:
            self["x"] = world_x
            self["z"] = world_z
        else:
            self["x"] = world_x - self.room["x"]
            self["z"] = world_z - self.room["z"]
        self.clamp_to_room()

    def move_from_view(self, view: dict | None = None) -> None:
        view = view or self.view
        if view is None:
            return
        entity = view["entity"]
        self.move_to_world(entity.x, entity.z)

    def resize_from_handle(
        self, handle_x: float, handle_z: float, entity_x: float, entity_z: float
    ) -> None:
        if self.room is None:
            max_width = MAX_APPLIANCE_SIZE
            max_depth = MAX_APPLIANCE_SIZE
        else:
            max_width = max(
                MIN_APPLIANCE_SIZE,
                min(MAX_APPLIANCE_SIZE, self.room["width"] - 0.08),
            )
            max_depth = max(
                MIN_APPLIANCE_SIZE,
                min(MAX_APPLIANCE_SIZE, self.room["depth"] - 0.08),
            )
        self["width"] = clamp_value(
            abs(handle_x - entity_x) * 2, MIN_APPLIANCE_SIZE, max_width
        )
        self["depth"] = clamp_value(
            abs(handle_z - entity_z) * 2, MIN_APPLIANCE_SIZE, max_depth
        )
        self["size"] = max(self["width"], self["depth"])
        self.clamp_to_room()

    def resize_from_handle_view(self, view: dict | None = None) -> None:
        view = view or self.view
        if view is None:
            return
        self.resize_from_handle(
            view["handle"].x,
            view["handle"].z,
            view["entity"].x,
            view["entity"].z,
        )

    def resize_height_from_handle(self, handle_y: float) -> None:
        self["height"] = clamp_value(
            handle_y - 0.24, MIN_APPLIANCE_SIZE, MAX_APPLIANCE_HEIGHT
        )
        self["size"] = max(self["width"], self["depth"])
        self.clamp_to_room()

    def resize_height_from_handle_view(self, view: dict | None = None) -> None:
        view = view or self.view
        if view is None:
            return
        self.resize_height_from_handle(view["height_handle"].y)

    def adjust_height(self, delta: float) -> None:
        self["height"] = clamp_value(
            self["height"] + delta, MIN_APPLIANCE_SIZE, MAX_APPLIANCE_HEIGHT
        )
        self["size"] = max(self["width"], self["depth"])

    def adjust_usage(
        self, monthly_kwh_fn, power_delta: float = 0.0, hours_delta: float = 0.0
    ) -> None:
        old_kwh = self["monthly_kwh"]
        self["power_watts"] = max(1.0, self["power_watts"] + power_delta)
        self["hours_per_day"] = clamp_value(
            self["hours_per_day"] + hours_delta, 0.0, 24.0
        )
        self["monthly_kwh"] = monthly_kwh_fn(
            self["power_watts"], self["hours_per_day"]
        )
        if self.room is not None:
            self.room["monthly_kwh"] = max(
                0.0, self.room["monthly_kwh"] + self["monthly_kwh"] - old_kwh
            )

    def sync_view(self, view: dict | None = None, editing: bool = False) -> None:
        view = view or self.view
        if view is None:
            return
        room = self.room or view["room"]
        self.clamp_to_room(room)
        world_x, world_z = self.world_position()
        width = self["width"]
        depth = self["depth"]
        height = self["height"]
        entity = view["entity"]
        entity.min_x = room["x"] - room["width"] / 2 + width / 2
        entity.max_x = room["x"] + room["width"] / 2 - width / 2
        entity.min_z = room["z"] - room["depth"] / 2 + depth / 2
        entity.max_z = room["z"] + room["depth"] / 2 - depth / 2
        entity.position = (world_x, height / 2, world_z)
        entity.scale = (width, height, depth)
        view["handle"].position = (
            world_x + width / 2,
            max(0.18, height + 0.10),
            world_z + depth / 2,
        )
        view["height_handle"].position = (world_x, height + 0.24, world_z)
        self.chart.sync_view(view, editing)

    def set_edit_enabled(self, view: dict | None, enabled: bool, charts_visible: bool) -> None:
        view = view or self.view
        if view is None:
            return
        view["entity"].collision = enabled
        self.set_node_interaction((view["handle"], view["height_handle"]), enabled)
        self.chart.set_visible(view, (not enabled) and charts_visible)
