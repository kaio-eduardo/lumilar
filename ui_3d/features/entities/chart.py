from __future__ import annotations

from typing import TYPE_CHECKING

from config import LOW_LIMIT_KWH, MEDIUM_LIMIT_KWH
from ui_3d.features.entities.shared import BaseEntity
from ui_3d.utils.appearance import appliance_name_scale

if TYPE_CHECKING:
    from ui_3d.features.entities.appliance import ApplianceEntity


class ChartEntity(BaseEntity):
    entity_type = "chart"
    id_key = "chart_id"
    visible_node_keys = ("chart_base", "chart_axis", "value_panel", "kwh_label")
    segment_count = 8
    segment_gap = 0.035

    def __init__(self, appliance: ApplianceEntity) -> None:
        super().__init__({"chart_id": appliance["id"]})
        self.appliance = appliance

    @property
    def height(self) -> float:
        return self.data.get("height", 0.55)

    def calculate_height(self, np_module, max_device_kwh: float) -> float:
        self.data["height"] = float(
            np_module.interp(
                [self.appliance["monthly_kwh"]],
                [0, max_device_kwh],
                [0.55, 4.25],
            )[0]
        )
        return self.height

    def footprint(self) -> tuple[float, float]:
        return (
            max(0.20, self.appliance["width"] * 0.92),
            max(0.20, self.appliance["depth"] * 0.92),
        )

    def segment_height(self, target_height: float | None = None) -> float:
        target_height = self.height if target_height is None else target_height
        return max(
            0.06,
            (target_height - self.segment_gap * (self.segment_count - 1))
            / self.segment_count,
        )

    def usage_level(self) -> str:
        monthly_kwh = self.appliance["monthly_kwh"]
        if monthly_kwh < LOW_LIMIT_KWH:
            return "LOW"
        if monthly_kwh < MEDIUM_LIMIT_KWH:
            return "MEDIUM"
        return "HIGH"

    def value_text(self) -> str:
        return f"{self.appliance['monthly_kwh']:.1f} kWh/mo\n{self.usage_level()}"

    def set_visible(self, view: dict | None = None, visible: bool = True) -> None:
        view = self.current_view(view)
        if view is None:
            return
        for bar in view["bars"]:
            bar.enabled = visible
        self.set_view_nodes_enabled(view, self.visible_node_keys, visible)

    def refresh_height(
        self,
        view: dict | None = None,
        *,
        np_module=None,
        max_device_kwh: float | None = None,
    ) -> float:
        view = self.current_view(view)
        if view is None:
            return self.height
        target_height = (
            self.calculate_height(np_module, max_device_kwh)
            if np_module is not None and max_device_kwh is not None
            else self.height
        )
        view["height"] = target_height
        self.data["height"] = target_height
        segment_count = max(1, len(view["bars"]))
        segment_height = max(
            0.06,
            (target_height - self.segment_gap * (segment_count - 1)) / segment_count,
        )
        for segment, bar in enumerate(view["bars"]):
            bar.target_height = segment_height
            bar.target_y = (segment + 0.5) * (segment_height + self.segment_gap)
            bar.scale_y = segment_height
        view["kwh_label"].text = self.value_text()
        return target_height

    def sync_view(self, view: dict | None = None, editing: bool = False) -> None:
        view = self.current_view(view)
        if view is None:
            return
        appliance = self.appliance
        world_x, world_z = appliance.world_position()
        height = appliance["height"]
        chart_width, chart_depth = self.footprint()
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
            chart_base_y + view["height"] + 0.36,
            world_z,
        )
        if "value_panel" in view:
            view["value_panel"].position = (
                world_x,
                chart_base_y + view["height"] + 0.48,
                world_z,
            )
            view["value_panel"].scale = (1.55, 0.58)
            view["value_panel"].render_queue = 0
        if "name_panel" in view:
            view["name_panel"].position = (
                world_x,
                height + 0.34,
                world_z,
            )
            view["name_panel"].scale = (
                max(0.76, min(1.60, len(appliance["name"]) * 0.095)),
                0.34,
            )
            view["name_panel"].render_queue = 0
        view["label"].position = (
            world_x,
            height + 0.31,
            world_z,
        )
        view["label"].scale = appliance_name_scale(appliance, editing) * 1.08
        view["kwh_label"].scale = 1.68 if editing else 1.56
        view["label"].render_queue = 10
        view["kwh_label"].render_queue = 10

    def reset_animation_pose(self, view: dict | None = None) -> None:
        view = self.current_view(view)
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

    def animate(
        self, invoke_fn, curve_obj, view: dict | None = None, start_index: int = 0
    ) -> int:
        view = self.current_view(view)
        if view is None:
            return start_index
        self.reset_animation_pose(view)
        base_y = self.appliance["height"] + 0.18
        index = start_index
        for bar in view["bars"]:
            delay = index * 0.018
            invoke_fn(
                bar.animate_scale_y,
                bar.target_height,
                duration=0.75,
                curve=curve_obj.out_expo,
                delay=delay,
            )
            invoke_fn(
                bar.animate_y,
                base_y + bar.target_y,
                duration=0.75,
                curve=curve_obj.out_expo,
                delay=delay,
            )
            index += 1
        return index

    @classmethod
    def animate_views(cls, appliance_views: list[dict], invoke_fn, curve_obj) -> None:
        index = 0
        for view in appliance_views:
            index = view["data"].chart.animate(invoke_fn, curve_obj, view, index)
