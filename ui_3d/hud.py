from __future__ import annotations


def panel_size_for_text(
    text_value: str, scale: float, minimum: tuple[float, float]
) -> tuple[float, float]:
    if hasattr(scale, "x"):
        scale = scale.x
    lines = text_value.splitlines() or [""]
    longest = max(len(line) for line in lines)
    width = max(minimum[0], min(0.90, longest * scale * 0.0095 + 0.10))
    height = max(minimum[1], min(0.86, len(lines) * scale * 0.032 + 0.08))
    return (width, height)


class SceneHud:
    panel_color = (250, 252, 255, 235)
    panel_strong = (255, 255, 255, 246)
    border_color = (31, 44, 61, 150)
    ink = (17, 26, 39)
    muted = (71, 87, 105)
    accent = (42, 132, 184)
    key_fill = (222, 239, 250)
    origin_x = -0.84
    right_x = 0.405
    top_y = 0.455
    inspect_y = -0.405

    def __init__(self, Entity, Text, camera, color) -> None:
        self.Entity = Entity
        self.Text = Text
        self.camera = camera
        self.color = color

        self.left_bg, self.left_border = self._card((-0.61, 0.425, 0.09), (0.52, 0.13))
        self.left_accent = self._panel((self.origin_x - 0.014, 0.425, 0.07), (0.008, 0.085), self.accent)
        self.title = self._text("Lumilar", (self.origin_x + 0.025, 0.462, -0.02), 0.98)
        self.info = self._text("", (self.origin_x + 0.025, 0.402, -0.02), 0.58, self.muted)

        self.right_bg, self.right_border = self._card((0.61, 0.325, 0.09), (0.42, 0.28))
        self.right_accent = self._panel((self.right_x - 0.014, 0.325, 0.07), (0.008, 0.17), self.accent)
        self.detail = self._text("", (self.right_x + 0.025, 0.435, -0.02), 0.58)

        self.inspect_bg, self.inspect_border = self._card((0, self.inspect_y, 0.07), (0.40, 0.076), False)
        self.inspect_key = self._panel((-0.17, self.inspect_y, 0.06), (0.050, 0.046), self.key_fill, False)
        self.inspect_key_text = self._text("E", (-0.181, self.inspect_y - 0.014, -0.02), 0.62, self.ink, False)
        self.inspect_text = self._text("", (-0.125, self.inspect_y - 0.015, -0.02), 0.64, self.ink, False)

        self.device_panel, self.device_border = self._card((0, 0.02, 0.05), (0.68, 0.46), False)
        self.device_header = self._panel((0, 0.225, 0.045), (0.62, 0.060), (232, 244, 252, 235), False)
        self.device_accent = self._panel((-0.315, 0.01, 0.04), (0.008, 0.36), self.accent, False)
        self.device_title = self._text("", (-0.285, 0.185, -0.02), 0.86, self.ink, False)
        self.device_text = self._text("", (-0.285, 0.105, -0.02), 0.62, self.muted, False)

        self.help_bg, self.help_border = self._card((-0.595, -0.08, 0.04), (0.46, 0.52), False)
        self.help_accent = self._panel((-0.810, -0.08, 0.03), (0.008, 0.46), (223, 163, 58), False)
        self.help_text = self._text("", (-0.785, 0.145, -0.02), 0.53, self.ink, False)

        self.set_mode(False)
        self.set_help_visible(False)

    def _rgba(self, rgba: tuple[int, ...]):
        return self.color.rgba32(*rgba) if len(rgba) == 4 else self.color.rgb32(*rgba)

    def _panel(
        self,
        position: tuple[float, float, float],
        scale: tuple[float, float],
        rgba: tuple[int, ...] | None = None,
        enabled: bool = True,
    ):
        rgba = rgba or self.panel_color
        return self.Entity(
            parent=self.camera.ui,
            model="quad",
            position=position,
            scale=scale,
            color=self._rgba(rgba),
            enabled=enabled,
        )

    def _card(
        self,
        position: tuple[float, float, float],
        scale: tuple[float, float],
        enabled: bool = True,
    ):
        bg = self._panel(position, scale, self.panel_color, enabled)
        border = self._panel(
            (position[0], position[1], position[2] - 0.012),
            (scale[0] + 0.008, scale[1] + 0.008),
            self.border_color,
            enabled,
        )
        return bg, border

    def _text(
        self,
        text: str,
        position: tuple[float, float, float],
        scale: float,
        rgba: tuple[int, ...] | None = None,
        enabled: bool = True,
    ):
        return self.Text(
            parent=self.camera.ui,
            text=text,
            position=position,
            scale=scale,
            color=self._rgba(rgba or self.ink),
            enabled=enabled,
        )

    def _set_enabled(self, items: tuple, visible: bool) -> None:
        for item in items:
            item.enabled = visible

    def set_mode(self, editing: bool) -> None:
        self.info.text = (
            "Edit | drag items | C/T/Y room | F/G/N device | ? help"
            if editing
            else "Walk | WASD + mouse | E inspect | H charts | Tab edit | ? help"
        )
        self.sync_panels()

    def set_detail(self, text: str) -> None:
        self.detail.text = text
        self.sync_panels()

    def sync_panels(self) -> None:
        left_width, left_height = panel_size_for_text(
            f"{self.title.text}\n{self.info.text}", self.info.scale, (0.50, 0.12)
        )
        self.left_bg.scale = (left_width, left_height)
        self.left_border.scale = (left_width + 0.008, left_height + 0.008)
        self.left_bg.position = (self.origin_x + left_width / 2 - 0.015, 0.425, 0.09)
        self.left_border.position = (self.left_bg.x, self.left_bg.y, 0.078)
        self.left_accent.position = (self.origin_x - 0.014, 0.425, 0.07)
        self.left_accent.scale = (0.008, max(0.075, left_height - 0.038))

        right_width, right_height = panel_size_for_text(
            self.detail.text, self.detail.scale, (0.40, 0.20)
        )
        self.right_bg.scale = (right_width, right_height)
        self.right_border.scale = (right_width + 0.008, right_height + 0.008)
        self.right_bg.position = (
            self.right_x + right_width / 2 + 0.002,
            self.top_y - right_height / 2 + 0.008,
            0.09,
        )
        self.right_border.position = (self.right_bg.x, self.right_bg.y, 0.078)
        self.right_accent.position = (
            self.right_x - 0.014,
            self.top_y - right_height / 2 + 0.008,
            0.07,
        )
        self.right_accent.scale = (0.008, max(0.12, right_height - 0.038))

    def close_device_info(self) -> None:
        self._set_enabled(self._device_items(), False)

    def device_info_open(self) -> bool:
        return bool(self.device_panel.enabled)

    def show_device_info(self, title: str, body: str) -> None:
        self.device_title.text = title
        self.device_text.text = body
        panel_width, panel_height = panel_size_for_text(
            f"{title}\n{body}", self.device_text.scale, (0.60, 0.38)
        )
        panel_width = min(0.76, max(0.60, panel_width))
        panel_height = min(0.56, max(0.38, panel_height))
        left = -panel_width / 2 + 0.052
        top = panel_height / 2

        self.device_panel.scale = (panel_width, panel_height)
        self.device_border.scale = (panel_width + 0.008, panel_height + 0.008)
        self.device_header.scale = (panel_width - 0.050, 0.060)
        self.device_header.y = top - 0.048
        self.device_accent.scale = (0.008, panel_height - 0.055)
        self.device_accent.x = -panel_width / 2 + 0.018
        self.device_title.x = left
        self.device_title.y = top - 0.074
        self.device_text.x = left
        self.device_text.y = top - 0.150
        self._set_enabled(self._device_items(), True)

    def update_inspect_prompt(self, label: str | None) -> None:
        show_prompt = bool(label)
        if label:
            self.inspect_text.text = f"Inspect {label}"
            width, _height = panel_size_for_text(
                f"E {self.inspect_text.text}", self.inspect_text.scale, (0.34, 0.076)
            )
            left = -width / 2
            self.inspect_bg.scale = (width, 0.076)
            self.inspect_border.scale = (width + 0.008, 0.084)
            self.inspect_key.position = (left + 0.036, self.inspect_y, 0.06)
            self.inspect_key_text.position = (left + 0.025, self.inspect_y - 0.014, -0.02)
            self.inspect_text.position = (left + 0.072, self.inspect_y - 0.015, -0.02)
        self._set_enabled(self._inspect_items(), show_prompt)

    def set_help_visible(self, visible: bool) -> None:
        self.help_text.text = (
            "Commands\n"
            "Walk: WASD move, mouse look\n"
            "Tab: switch walk/edit\n"
            "E: inspect focused device\n"
            "H: show/hide energy charts\n"
            "R: replay chart animation\n"
            "C/T/Y: room color/texture/mode\n"
            "F/G/N: device color/texture/mode\n"
            "B/M/V: floor texture/mode/sky\n"
            "I/K/U/J: adjust usage\n"
            "PgUp/PgDn: selected height\n"
            "L: toggle or move light\n"
            "Esc: close or quit"
        )
        self._set_enabled((self.help_bg, self.help_border, self.help_accent, self.help_text), visible)

    def toggle_help(self) -> None:
        self.set_help_visible(not self.help_bg.enabled)

    def _device_items(self) -> tuple:
        return (
            self.device_panel,
            self.device_border,
            self.device_header,
            self.device_accent,
            self.device_title,
            self.device_text,
        )

    def _inspect_items(self) -> tuple:
        return (
            self.inspect_bg,
            self.inspect_border,
            self.inspect_key,
            self.inspect_key_text,
            self.inspect_text,
        )
