from __future__ import annotations

import math

from config import WALK_EYE_HEIGHT, WALK_SPEED, WALK_TURN_SPEED
from ui_3d.utils.scene_utils import clamp_value


class SceneCameraController:
    def __init__(
        self,
        camera,
        scene_frame: dict,
        scene_bounds: dict,
        mouse_sensitivity: float = 70.0,
    ) -> None:
        self.camera = camera
        self.scene_frame = scene_frame
        self.scene_bounds = scene_bounds
        self.mouse_sensitivity = mouse_sensitivity
        self.state = {
            "mode": "walk",
            "angle": 0.0,
            "distance": max(12.0, max(scene_frame["width"], scene_frame["depth"]) * 1.4),
            "height": max(7.0, max(scene_frame["width"], scene_frame["depth"]) * 0.55),
            "edit_x": scene_frame["center_x"],
            "edit_z": scene_frame["center_z"],
            "walk_x": scene_frame["center_x"],
            "walk_z": scene_bounds["min_z"] + 0.5,
            "heading": 0.0,
            "pitch": 0.0,
            "charts_visible": True,
            "light_key_down": False,
        }

    def is_editing(self) -> bool:
        return self.state["mode"] == "edit"

    def set_editing(self, enabled: bool) -> None:
        self.state["mode"] = "edit" if enabled else "walk"

    def aim_edit(self) -> None:
        largest_span = max(self.scene_frame["width"], self.scene_frame["depth"])
        self.camera.orthographic = True
        self.camera.fov = largest_span * 1.25
        self.camera.position = (
            self.state["edit_x"],
            max(12.0, largest_span * 1.25),
            self.state["edit_z"],
        )
        self.camera.rotation = (90, 0, 0)

    def aim_walk(self) -> None:
        self.camera.orthographic = False
        self.camera.fov = 60
        self.camera.position = (
            self.state["walk_x"],
            WALK_EYE_HEIGHT,
            self.state["walk_z"],
        )
        self.camera.rotation = (self.state["pitch"], self.state["heading"], 0)

    def aim(self) -> None:
        if self.is_editing():
            self.aim_edit()
        else:
            self.aim_walk()

    def clamp_walk_position(self) -> None:
        self.state["walk_x"] = clamp_value(
            self.state["walk_x"], self.scene_bounds["min_x"], self.scene_bounds["max_x"]
        )
        self.state["walk_z"] = clamp_value(
            self.state["walk_z"], self.scene_bounds["min_z"], self.scene_bounds["max_z"]
        )

    def update_after_frame_change(self) -> None:
        self.state["distance"] = max(
            self.state["distance"],
            max(self.scene_frame["width"], self.scene_frame["depth"]) * 1.15,
        )
        self.clamp_walk_position()

    def zoom(self, delta: float) -> None:
        self.state["distance"] = clamp_value(self.state["distance"] + delta, 6.0, 40.0)
        self.aim()

    def update_walk(self, held_keys, mouse, dt: float) -> bool:
        if mouse.locked:
            self.state["heading"] += mouse.velocity[0] * self.mouse_sensitivity
            self.state["pitch"] = clamp_value(
                self.state["pitch"] - mouse.velocity[1] * self.mouse_sensitivity,
                -55.0,
                55.0,
            )
        turn = held_keys["right arrow"] - held_keys["left arrow"]
        if turn:
            self.state["heading"] += turn * WALK_TURN_SPEED * dt
        forward = held_keys["w"] - held_keys["s"]
        strafe = held_keys["d"] - held_keys["a"]
        moved = bool(forward or strafe or turn or mouse.velocity[0] or mouse.velocity[1])
        if not moved:
            return False

        heading = math.radians(self.state["heading"])
        next_x = self.state["walk_x"]
        next_z = self.state["walk_z"]
        next_x += math.sin(heading) * forward * WALK_SPEED * dt
        next_z += math.cos(heading) * forward * WALK_SPEED * dt
        next_x += math.cos(heading) * strafe * WALK_SPEED * dt
        next_z -= math.sin(heading) * strafe * WALK_SPEED * dt
        self.state["walk_x"] = next_x
        self.state["walk_z"] = next_z
        self.clamp_walk_position()
        self.aim()
        return True

    def update_edit_pan(self, held_keys, dt: float) -> bool:
        pan_x = held_keys["d"] - held_keys["a"]
        pan_z = held_keys["w"] - held_keys["s"]
        if not pan_x and not pan_z:
            return False
        pan_speed = max(3.0, max(self.scene_frame["width"], self.scene_frame["depth"]) * 0.45)
        self.state["edit_x"] += pan_x * pan_speed * dt
        self.state["edit_z"] += pan_z * pan_speed * dt
        self.aim()
        return True
