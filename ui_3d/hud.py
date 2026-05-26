from __future__ import annotations


def panel_size_for_text(
    text_value: str, scale: float, minimum: tuple[float, float]
) -> tuple[float, float]:
    scale = text_scale_value(scale)
    lines = text_value.splitlines() or [""]
    longest = max(len(line) for line in lines)
    width = max(minimum[0], min(0.90, longest * scale * 0.0095 + 0.10))
    height = max(minimum[1], min(0.86, len(lines) * scale * 0.032 + 0.08))
    return (width, height)


def text_scale_value(scale) -> float:
    return float(scale.x if hasattr(scale, "x") else scale)


class SceneHud:
    panel_color = (255, 255, 255, 232)
    panel_strong = (255, 255, 255, 248)
    border_color = (124, 143, 166, 115)
    ink = (17, 26, 39)
    muted = (71, 87, 105)
    accent = (31, 137, 214)
    key_fill = (255, 255, 255, 248)
    origin_x = -0.84
    right_x = 0.405
    top_y = 0.455
    inspect_y = -0.405

    def __init__(self, Entity, Text, camera, color) -> None:
        self.Entity = Entity
        self.Text = Text
        self.camera = camera
        self.color = color

        self.left_bg, self.left_border = self._card((-0.61, 0.425, 0.09), (0.58, 0.14))
        self.left_accent = self._panel((self.origin_x - 0.014, 0.425, 0.07), (0.007, 0.082), self.accent)
        self.title = self._text("Lumilar", (self.origin_x + 0.035, 0.462, -0.02), 1.02, origin=(-0.5, 0))
        self.info = self._text("", (self.origin_x + 0.035, 0.402, -0.02), 0.52, self.muted, origin=(-0.5, 0))

        self.right_bg, self.right_border = self._card((0.61, 0.325, 0.09), (0.42, 0.26))
        self.right_accent = self._panel((self.right_x - 0.014, 0.325, 0.07), (0.007, 0.17), self.accent)
        self.detail = self._text("", (self.right_x + 0.025, 0.435, -0.02), 0.56)

        self.inspect_bg, self.inspect_border = self._card((0, self.inspect_y, 0.07), (0.42, 0.082), False)
        self.inspect_key_border = self._panel((-0.17, self.inspect_y, 0.052), (0.060, 0.054), self.border_color, False)
        self.inspect_key = self._panel((-0.17, self.inspect_y, 0.064), (0.052, 0.046), self.key_fill, False)
        self.inspect_key_text = self._text("E", (-0.17, self.inspect_y - 0.002, -0.02), 0.64, self.ink, False, (0, 0))
        self.inspect_text = self._text("", (-0.116, self.inspect_y - 0.002, -0.02), 0.64, self.ink, False, (-0.5, 0))

        self.device_panel, self.device_border = self._card((0, 0.02, 0.05), (0.72, 0.54), False)
        self.device_title_panel = self._panel((0, 0.225, 0.045), (0.62, 0.086), (241, 248, 253, 242), False)
        self.device_accent = self._panel((-0.335, 0.01, 0.04), (0.007, 0.43), self.accent, False)
        self.device_title = self._text("", (-0.285, 0.185, -0.02), 1.16, self.ink, False)
        self.device_usage_heading = self._text("Usage", (-0.285, 0.095, -0.02), 0.58, self.accent, False)
        self.device_usage_text = self._text("", (-0.285, 0.050, -0.02), 0.58, self.muted, False)
        self.device_separator = self._panel((0, -0.035, 0.043), (0.60, 0.003), self.border_color, False)
        self.device_engine_heading = self._text("Engine", (-0.285, -0.070, -0.02), 0.58, self.accent, False)
        self.device_engine_text = self._text("", (-0.285, -0.115, -0.02), 0.58, self.muted, False)
        self.device_hint_text = self._text("", (-0.285, -0.235, -0.02), 0.48, self.muted, False)

        self.help_bg, self.help_border = self._card((-0.560, -0.08, 0.04), (0.54, 0.60), False)
        self.help_accent = self._panel((-0.810, -0.08, 0.03), (0.008, 0.52), self.accent, False)
        self.help_text = self._text("", (-0.780, 0.185, -0.02), 0.50, self.ink, False, (-0.5, 0.5))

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
        origin: tuple[float, float] | None = None,
    ):
        kwargs = {}
        if origin is not None:
            kwargs["origin"] = origin
        return self.Text(
            parent=self.camera.ui,
            text=text,
            position=position,
            scale=scale,
            color=self._rgba(rgba or self.ink),
            enabled=enabled,
            **kwargs,
        )

    def _set_enabled(self, items: tuple, visible: bool) -> None:
        for item in items:
            item.enabled = visible

    def set_mode(self, editing: bool) -> None:
        self.info.text = (
            "Edit | drag items | C/T/Y room\nF/G/N device | B/M/V scene | ? help"
            if editing
            else "Walk | WASD + mouse | E inspect\nN texture mode | H charts | Tab edit"
        )
        self.sync_panels()

    def set_detail(self, text: str) -> None:
        self.detail.text = text
        self.sync_panels()

    def sync_panels(self) -> None:
        left_width, left_height = panel_size_for_text(
            f"{self.title.text}\n{self.info.text}", self.info.scale, (0.58, 0.14)
        )
        left_width = min(0.94, left_width + 0.055)
        left_height = min(0.28, left_height + 0.026)
        self.left_bg.scale = (left_width, left_height)
        self.left_border.scale = (left_width + 0.008, left_height + 0.008)
        self.left_bg.position = (self.origin_x + left_width / 2 - 0.015, 0.425, 0.09)
        self.left_border.position = (self.left_bg.x, self.left_bg.y, 0.078)
        self.left_accent.position = (self.origin_x - 0.014, 0.425, 0.07)
        self.left_accent.scale = (0.008, max(0.090, left_height - 0.038))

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

    def _split_device_body(self, body: str) -> tuple[str, str, str]:
        sections = body.split("\n\n")
        usage = sections[0] if sections else ""
        engine = sections[1] if len(sections) > 1 else ""
        hint = sections[2] if len(sections) > 2 else ""

        def remove_heading(text: str, heading: str) -> str:
            lines = text.splitlines()
            if lines and lines[0].strip().lower() == heading.lower():
                return "\n".join(lines[1:])
            return text

        return remove_heading(usage, "Usage"), remove_heading(engine, "Engine"), hint

    def show_device_info(self, title: str, body: str) -> None:
        title = str(title or "")
        body = str(body or "")
        self.device_title.text = title
        usage_text, engine_text, hint_text = self._split_device_body(body)
        self.device_usage_text.text = usage_text
        self.device_engine_text.text = engine_text
        self.device_hint_text.text = hint_text

        usage_width, usage_height = panel_size_for_text(
            usage_text, self.device_usage_text.scale, (0.44, 0.08)
        )
        engine_width, engine_height = panel_size_for_text(
            engine_text, self.device_engine_text.scale, (0.44, 0.08)
        )
        title_width, _title_height = panel_size_for_text(
            title, self.device_title.scale, (0.52, 0.08)
        )
        panel_width = min(
            0.84,
            max(0.66, title_width, usage_width + 0.11, engine_width + 0.11),
        )
        panel_height = min(
            0.68,
            max(0.52, usage_height + engine_height + 0.34 + (0.045 if hint_text else 0)),
        )
        left = -panel_width / 2 + 0.052
        top = panel_height / 2
        usage_lines = max(1, len(usage_text.splitlines()))
        usage_block = (
            usage_lines * text_scale_value(self.device_usage_text.scale) * 0.035
        )
        separator_y = top - 0.225 - usage_block

        self.device_panel.scale = (panel_width, panel_height)
        self.device_border.scale = (panel_width + 0.008, panel_height + 0.008)
        self.device_title_panel.scale = (panel_width - 0.064, 0.088)
        self.device_title_panel.y = top - 0.064
        self.device_accent.scale = (0.007, panel_height - 0.060)
        self.device_accent.x = -panel_width / 2 + 0.018
        self.device_title.x = left
        self.device_title.y = top - 0.092
        self.device_usage_heading.x = left
        self.device_usage_heading.y = top - 0.165
        self.device_usage_text.x = left
        self.device_usage_text.y = top - 0.207
        self.device_separator.scale = (panel_width - 0.120, 0.003)
        self.device_separator.y = separator_y
        self.device_engine_heading.x = left
        self.device_engine_heading.y = separator_y - 0.044
        self.device_engine_text.x = left
        self.device_engine_text.y = separator_y - 0.086
        self.device_hint_text.x = left
        self.device_hint_text.y = -panel_height / 2 + 0.047
        self._set_enabled(self._device_items(), True)

    def update_inspect_prompt(self, label: str | None) -> None:
        show_prompt = bool(label)
        if label:
            self.inspect_text.text = f"Inspect {label}"
            width, _height = panel_size_for_text(
                f"E {self.inspect_text.text}", self.inspect_text.scale, (0.38, 0.082)
            )
            left = -width / 2
            self.inspect_bg.scale = (width, 0.082)
            self.inspect_border.scale = (width + 0.008, 0.090)
            key_x = left + 0.046
            text_x = left + 0.092
            self.inspect_key_border.position = (key_x, self.inspect_y, 0.052)
            self.inspect_key.position = (key_x, self.inspect_y, 0.064)
            self.inspect_key_text.position = (key_x, self.inspect_y - 0.002, -0.02)
            self.inspect_text.position = (text_x, self.inspect_y - 0.002, -0.02)
        self._set_enabled(self._inspect_items(), show_prompt)

    def set_help_visible(self, visible: bool) -> None:
        self.help_text.text = (
            "Commands\n"
            "Walk\n"
            "WASD + mouse: move and look\n"
            "E: inspect focused appliance\n"
            "N: focused appliance texture mode\n"
            "H: show/hide charts | R: replay charts\n"
            "Tab: edit mode | Esc: close or quit\n\n"
            "Edit\n"
            "Drag: move/resize selected objects\n"
            "C/T/Y: room color, texture, mode\n"
            "F/G/N: appliance color, texture, mode\n"
            "B/M/V: floor texture, floor mode, sky\n"
            "I/K: power | U/J: hours per day\n"
            "PgUp/PgDn: height | L: scene light"
        )
        self._set_enabled((self.help_bg, self.help_border, self.help_accent, self.help_text), visible)

    def toggle_help(self) -> None:
        self.set_help_visible(not self.help_bg.enabled)

    def _device_items(self) -> tuple:
        return (
            self.device_panel,
            self.device_border,
            self.device_title_panel,
            self.device_accent,
            self.device_title,
            self.device_usage_heading,
            self.device_usage_text,
            self.device_separator,
            self.device_engine_heading,
            self.device_engine_text,
            self.device_hint_text,
        )

    def _inspect_items(self) -> tuple:
        return (
            self.inspect_bg,
            self.inspect_border,
            self.inspect_key_border,
            self.inspect_key,
            self.inspect_key_text,
            self.inspect_text,
        )
