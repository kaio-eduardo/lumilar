from __future__ import annotations

from tkinter import StringVar, Toplevel, colorchooser, filedialog, messagebox
from tkinter import ttk

from config import (
    DEFAULT_TEXTURE_MODE,
    MAX_APPLIANCE_HEIGHT,
    MAX_APPLIANCE_SIZE,
    SKY_COLOR_PRESETS,
    TEXTURE_PRESETS,
)
from data import (
    fetch_appliances,
    fetch_scene_settings,
    update_appliance_layout,
    update_appliance_style,
    update_room_color,
    update_room_layout,
    update_room_texture,
    update_room_texture_mode,
    update_scene_setting,
)


class EditorDialogsMixin:
    def selected_appliance(self) -> dict | None:
        selection = self.appliance_tree.selection()
        if not selection:
            return None
        appliance_id = int(selection[0])
        return next(
            (item for item in fetch_appliances() if item["id"] == appliance_id),
            None,
        )

    def open_appliance_editor(self) -> None:
        appliance = self.selected_appliance()
        if appliance is None:
            messagebox.showinfo("Editar aparelho", "Selecione um eletrodomestico para editar.")
            return

        editor = Toplevel(self.root)
        editor.title("Editar aparelho")
        editor.geometry("460x430")
        editor.resizable(False, False)

        x_var = StringVar(value=f"{appliance['x']:.2f}")
        z_var = StringVar(value=f"{appliance['z']:.2f}")
        width_var = StringVar(value=f"{appliance['width']:.2f}")
        depth_var = StringVar(value=f"{appliance['depth']:.2f}")
        height_var = StringVar(value=f"{appliance['height']:.2f}")
        color_var = StringVar(value=appliance.get("color", ""))
        texture_var = StringVar(value=appliance.get("side_texture", ""))
        texture_mode_var = StringVar(value=appliance.get("side_texture_mode", DEFAULT_TEXTURE_MODE))

        panel = ttk.Frame(editor, padding=18)
        panel.pack(fill="both", expand=True)
        panel.columnconfigure(0, weight=1)
        panel.columnconfigure(1, weight=1)
        panel.columnconfigure(2, weight=0)

        ttk.Label(panel, text=appliance["name"]).grid(
            row=0, column=0, columnspan=3, sticky="w", pady=(0, 12)
        )
        ttk.Label(panel, text="X (m)").grid(row=1, column=0, sticky="w", padx=(0, 8))
        ttk.Label(panel, text="Z (m)").grid(row=1, column=1, sticky="w")
        ttk.Entry(panel, textvariable=x_var).grid(
            row=2, column=0, sticky="ew", padx=(0, 8), pady=(4, 10)
        )
        ttk.Entry(panel, textvariable=z_var).grid(row=2, column=1, sticky="ew", pady=(4, 10))

        ttk.Label(panel, text="Largura (m)").grid(row=3, column=0, sticky="w", padx=(0, 8))
        ttk.Label(panel, text="Comprimento (m)").grid(row=3, column=1, sticky="w")
        ttk.Entry(panel, textvariable=width_var).grid(
            row=4, column=0, sticky="ew", padx=(0, 8), pady=(4, 10)
        )
        ttk.Entry(panel, textvariable=depth_var).grid(row=4, column=1, sticky="ew", pady=(4, 10))

        ttk.Label(panel, text="Altura (m)").grid(row=5, column=0, sticky="w", padx=(0, 8))
        ttk.Entry(panel, textvariable=height_var).grid(
            row=6, column=0, sticky="ew", padx=(0, 8), pady=(4, 10)
        )
        ttk.Label(
            panel,
            text=(
                f"Largura/comprimento ate {MAX_APPLIANCE_SIZE:.2f} m; "
                f"altura ate {MAX_APPLIANCE_HEIGHT:.2f} m."
            ),
        ).grid(row=6, column=1, columnspan=2, sticky="w", pady=(4, 10))

        ttk.Label(panel, text="Cor do aparelho").grid(row=7, column=0, columnspan=3, sticky="w")
        ttk.Entry(panel, textvariable=color_var).grid(
            row=8, column=0, columnspan=2, sticky="ew", pady=(4, 10), padx=(0, 8)
        )
        ttk.Button(
            panel,
            text="Escolher",
            command=lambda: self.pick_color(color_var, editor),
        ).grid(row=8, column=2, sticky="ew", pady=(4, 10))

        ttk.Label(panel, text="Textura das laterais").grid(row=9, column=0, columnspan=3, sticky="w")
        texture_combo = ttk.Combobox(panel, textvariable=texture_var, values=TEXTURE_PRESETS)
        texture_combo.grid(row=10, column=0, columnspan=2, sticky="ew", pady=(4, 10), padx=(0, 8))
        ttk.Button(
            panel,
            text="Arquivo",
            command=lambda: self.pick_texture(texture_var, editor),
        ).grid(row=10, column=2, sticky="ew", pady=(4, 10))

        ttk.Label(panel, text="Modo da textura").grid(row=11, column=0, columnspan=3, sticky="w")
        ttk.Combobox(
            panel,
            textvariable=texture_mode_var,
            values=("repeat", "stretch"),
            state="readonly",
        ).grid(row=12, column=0, columnspan=3, sticky="ew", pady=(4, 16))

        def save_values() -> None:
            try:
                update_appliance_layout(
                    appliance["id"],
                    float(x_var.get().replace(",", ".")),
                    float(z_var.get().replace(",", ".")),
                    float(width_var.get().replace(",", ".")),
                    float(depth_var.get().replace(",", ".")),
                    float(height_var.get().replace(",", ".")),
                )
                update_appliance_style(
                    appliance["id"],
                    color_var.get().strip(),
                    texture_var.get().strip(),
                    texture_mode_var.get(),
                )
            except ValueError as exc:
                messagebox.showwarning("Editar aparelho", str(exc), parent=editor)
                return
            self.refresh_tables()
            editor.destroy()

        ttk.Button(panel, text="Salvar aparelho", command=save_values).grid(
            row=13, column=0, columnspan=3, sticky="ew"
        )

    def selected_room(self, room_name: str | None = None) -> dict | None:
        selected_name = room_name if room_name is not None else self.room_var.get()
        return next((item for item in self.rooms if item["name"] == selected_name), None)

    def open_room_layout_editor(self) -> None:
        if not self.rooms:
            messagebox.showinfo("Editar planta", "Cadastre um comodo antes de editar a planta.")
            return

        editor = Toplevel(self.root)
        editor.title("Editar planta dos comodos")
        editor.geometry("360x310")
        editor.resizable(False, False)

        room_var = StringVar(value=self.room_var.get() or self.rooms[0]["name"])
        x_var = StringVar()
        z_var = StringVar()
        width_var = StringVar()
        depth_var = StringVar()

        panel = ttk.Frame(editor, padding=18)
        panel.pack(fill="both", expand=True)
        panel.columnconfigure(0, weight=1)
        panel.columnconfigure(1, weight=1)

        ttk.Label(panel, text="Comodo").grid(row=0, column=0, columnspan=2, sticky="w")
        room_combo = ttk.Combobox(
            panel,
            textvariable=room_var,
            values=[room["name"] for room in self.rooms],
            state="readonly",
        )
        room_combo.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(4, 14))

        ttk.Label(panel, text="X (m)").grid(row=2, column=0, sticky="w", padx=(0, 8))
        ttk.Label(panel, text="Z (m)").grid(row=2, column=1, sticky="w")
        ttk.Entry(panel, textvariable=x_var).grid(
            row=3, column=0, sticky="ew", padx=(0, 8), pady=(4, 12)
        )
        ttk.Entry(panel, textvariable=z_var).grid(row=3, column=1, sticky="ew", pady=(4, 12))

        ttk.Label(panel, text="Largura (m)").grid(row=4, column=0, sticky="w", padx=(0, 8))
        ttk.Label(panel, text="Profundidade (m)").grid(row=4, column=1, sticky="w")
        ttk.Entry(panel, textvariable=width_var).grid(
            row=5, column=0, sticky="ew", padx=(0, 8), pady=(4, 16)
        )
        ttk.Entry(panel, textvariable=depth_var).grid(row=5, column=1, sticky="ew", pady=(4, 16))

        ttk.Label(
            panel,
            text="A barra e os textos do comodo acompanham esta posicao no 3D.",
            wraplength=320,
        ).grid(row=6, column=0, columnspan=2, sticky="w", pady=(0, 14))

        def load_values(_event=None) -> None:
            room = self.selected_room(room_var.get())
            if room is None:
                return
            x_var.set(f"{room['x']:.2f}")
            z_var.set(f"{room['z']:.2f}")
            width_var.set(f"{room['width']:.2f}")
            depth_var.set(f"{room['depth']:.2f}")

        def save_values() -> None:
            room = self.selected_room(room_var.get())
            if room is None:
                return
            try:
                update_room_layout(
                    room["id"],
                    float(x_var.get().replace(",", ".")),
                    float(z_var.get().replace(",", ".")),
                    float(width_var.get().replace(",", ".")),
                    float(depth_var.get().replace(",", ".")),
                )
            except ValueError as exc:
                messagebox.showwarning("Editar planta", str(exc), parent=editor)
                return
            self.refresh_rooms()
            self.room_var.set(room_var.get())
            editor.destroy()

        room_combo.bind("<<ComboboxSelected>>", load_values)
        load_values()
        ttk.Button(panel, text="Salvar alteracoes", command=save_values).grid(
            row=7, column=0, columnspan=2, sticky="ew"
        )

    def open_scene_style_editor(self) -> None:
        if not self.rooms:
            messagebox.showinfo("Personalizar 3D", "Cadastre um comodo antes de personalizar.")
            return

        editor = Toplevel(self.root)
        editor.title("Personalizar 3D")
        editor.geometry("460x470")
        editor.resizable(False, False)

        settings = fetch_scene_settings()
        room_var = StringVar(value=self.room_var.get() or self.rooms[0]["name"])
        room_color_var = StringVar()
        room_texture_var = StringVar()
        room_texture_mode_var = StringVar()
        main_texture_var = StringVar(value=settings["main_floor_texture"])
        main_texture_mode_var = StringVar(
            value=settings.get("main_floor_texture_mode", DEFAULT_TEXTURE_MODE)
        )
        sky_color_var = StringVar(value=settings["sky_color"])

        panel = ttk.Frame(editor, padding=18)
        panel.pack(fill="both", expand=True)
        panel.columnconfigure(0, weight=1)
        panel.columnconfigure(1, weight=1)
        panel.columnconfigure(2, weight=0)

        ttk.Label(panel, text="Comodo").grid(row=0, column=0, columnspan=3, sticky="w")
        room_combo = ttk.Combobox(
            panel,
            textvariable=room_var,
            values=[room["name"] for room in self.rooms],
            state="readonly",
        )
        room_combo.grid(row=1, column=0, columnspan=3, sticky="ew", pady=(4, 12))

        ttk.Label(panel, text="Cor do piso do comodo").grid(row=2, column=0, columnspan=3, sticky="w")
        ttk.Entry(panel, textvariable=room_color_var).grid(
            row=3, column=0, columnspan=2, sticky="ew", pady=(4, 10), padx=(0, 8)
        )
        ttk.Button(
            panel,
            text="Escolher",
            command=lambda: self.pick_color(room_color_var, editor),
        ).grid(row=3, column=2, sticky="ew", pady=(4, 10))

        ttk.Label(panel, text="Textura do piso do comodo").grid(row=4, column=0, columnspan=3, sticky="w")
        room_texture_combo = ttk.Combobox(panel, textvariable=room_texture_var, values=TEXTURE_PRESETS)
        room_texture_combo.grid(row=5, column=0, columnspan=2, sticky="ew", pady=(4, 10), padx=(0, 8))
        ttk.Button(
            panel,
            text="Arquivo",
            command=lambda: self.pick_texture(room_texture_var, editor),
        ).grid(row=5, column=2, sticky="ew", pady=(4, 10))

        ttk.Label(panel, text="Modo da textura do comodo").grid(row=6, column=0, columnspan=3, sticky="w")
        ttk.Combobox(
            panel,
            textvariable=room_texture_mode_var,
            values=("repeat", "stretch"),
            state="readonly",
        ).grid(row=7, column=0, columnspan=3, sticky="ew", pady=(4, 10))

        ttk.Label(panel, text="Textura do piso principal").grid(row=8, column=0, columnspan=3, sticky="w")
        main_texture_combo = ttk.Combobox(panel, textvariable=main_texture_var, values=TEXTURE_PRESETS)
        main_texture_combo.grid(row=9, column=0, columnspan=2, sticky="ew", pady=(4, 10), padx=(0, 8))
        ttk.Button(
            panel,
            text="Arquivo",
            command=lambda: self.pick_texture(main_texture_var, editor),
        ).grid(row=9, column=2, sticky="ew", pady=(4, 10))

        ttk.Label(panel, text="Modo da textura principal").grid(row=10, column=0, columnspan=3, sticky="w")
        ttk.Combobox(
            panel,
            textvariable=main_texture_mode_var,
            values=("repeat", "stretch"),
            state="readonly",
        ).grid(row=11, column=0, columnspan=3, sticky="ew", pady=(4, 10))

        ttk.Label(panel, text="Cor do ceu").grid(row=12, column=0, columnspan=3, sticky="w")
        sky_combo = ttk.Combobox(panel, textvariable=sky_color_var, values=SKY_COLOR_PRESETS)
        sky_combo.grid(row=13, column=0, columnspan=2, sticky="ew", pady=(4, 16), padx=(0, 8))
        ttk.Button(
            panel,
            text="Escolher",
            command=lambda: self.pick_color(sky_color_var, editor),
        ).grid(row=13, column=2, sticky="ew", pady=(4, 16))

        def load_room_values(_event=None) -> None:
            room = self.selected_room(room_var.get())
            if room is None:
                return
            room_color_var.set(room.get("color", ""))
            room_texture_var.set(room.get("floor_texture", ""))
            room_texture_mode_var.set(room.get("floor_texture_mode", DEFAULT_TEXTURE_MODE))

        def save_values() -> None:
            room = self.selected_room(room_var.get())
            if room is None:
                return
            try:
                update_room_color(room["id"], room_color_var.get().strip())
                update_room_texture(room["id"], room_texture_var.get().strip())
                update_room_texture_mode(room["id"], room_texture_mode_var.get())
                update_scene_setting("main_floor_texture", main_texture_var.get().strip())
                update_scene_setting("main_floor_texture_mode", main_texture_mode_var.get())
                update_scene_setting("sky_color", sky_color_var.get().strip())
            except ValueError as exc:
                messagebox.showwarning("Personalizar 3D", str(exc), parent=editor)
                return
            self.refresh_rooms()
            self.room_var.set(room_var.get())
            editor.destroy()

        room_combo.bind("<<ComboboxSelected>>", load_room_values)
        load_room_values()
        ttk.Button(panel, text="Salvar personalizacao", command=save_values).grid(
            row=14, column=0, columnspan=3, sticky="ew"
        )

    def pick_color(self, target: StringVar, parent: Toplevel) -> None:
        chosen = colorchooser.askcolor(color=target.get() or "#ffffff", parent=parent)
        if chosen and chosen[1]:
            target.set(chosen[1])

    def pick_texture(self, target: StringVar, parent: Toplevel) -> None:
        filename = filedialog.askopenfilename(
            parent=parent,
            title="Escolher textura",
            filetypes=(
                ("Imagens", "*.png *.jpg *.jpeg *.bmp *.gif"),
                ("Todos os arquivos", "*.*"),
            ),
        )
        if filename:
            target.set(filename)

