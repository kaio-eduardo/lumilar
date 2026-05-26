from __future__ import annotations

from typing import TYPE_CHECKING

from ui_3d.features.energy_charts import chart_footprint, chart_value_text
from ui_3d.features.entities.shared import BaseEntity
from ui_3d.utils.appearance import appliance_name_scale

if TYPE_CHECKING:
    from ui_3d.features.entities.appliance import ApplianceEntity


class ChartEntity(BaseEntity):
    entity_type = "chart"
    id_key = "chart_id"

    def __init__(self, appliance: ApplianceEntity) -> None:
        super().__init__({"chart_id": appliance["id"]})
        self.appliance = appliance

    def set_visible(self, view: dict | None = None, visible: bool = True) -> None:
        view = view or self.view
        if view is None:
            return
        for bar in view["bars"]:
            bar.enabled = visible
        for key in ("chart_base", "chart_axis", "value_panel", "kwh_label", "label"):
            if key in view:
                view[key].enabled = visible

    def refresh_height(self, view: dict, target_height: float) -> None:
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
        view["kwh_label"].text = chart_value_text(self.appliance)

    def sync_view(self, view: dict | None = None, editing: bool = False) -> None:
        view = view or self.view
        if view is None:
            return
        appliance = self.appliance
        world_x, world_z = appliance.world_position()
        height = appliance["height"]
        chart_width, chart_depth = chart_footprint(appliance)
        chart_base_y = height + 0.18
        if "chart_base" in view:
            view["chart_base"].position = (world_x, chart_base_y - 0.065, world_z)
            view["chart_base"].scale = (
                chart_width * 1.18,
                0.055,
                chart_depth * 1.18,
            )
        if "chart_axis" in view:
            view["chart_axis"].position = (
                world_x + chart_width / 2 + 0.055,
                chart_base_y + view["height"] / 2,
                world_z + chart_depth / 2 + 0.055,
            )
            view["chart_axis"].scale = (0.035, max(0.25, view["height"]), 0.035)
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
        if "value_panel" in view:
            view["value_panel"].position = (
                world_x,
                chart_base_y + view["height"] + 0.39,
                world_z,
            )
            view["value_panel"].scale = (0.84, 0.28)
        view["label"].position = (
            world_x,
            chart_base_y + view["height"] + 0.70,
            world_z,
        )
        view["label"].scale = appliance_name_scale(appliance, editing)
        view["kwh_label"].scale = 0.82 if editing else 0.72

    def reset_animation_pose(self, view: dict | None = None) -> None:
        view = view or self.view
        if view is None:
            return
        appliance = self.appliance
        world_x, world_z = appliance.world_position()
        base_y = appliance["height"] + 0.18
        for bar in view["bars"]:
            bar.x = world_x
            bar.z = world_z
            bar.scale_y = 0.05
            bar.y = base_y + 0.04
