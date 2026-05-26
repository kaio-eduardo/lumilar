from __future__ import annotations

import subprocess
import sys
from tkinter import StringVar, Tk, Toplevel, colorchooser, filedialog, messagebox
from tkinter import ttk

from config import (
    APP_DIR,
    DEFAULT_TEXTURE_MODE,
    MAX_APPLIANCE_HEIGHT,
    MAX_APPLIANCE_SIZE,
    MIN_APPLIANCE_SIZE,
    SKY_COLOR_PRESETS,
    TEXTURE_PRESETS,
    VIEW3D_LOG_PATH,
)
from data import (
    add_appliance,
    add_room,
    consumption_color_name,
    delete_appliance,
    fetch_appliances,
    fetch_room_totals,
    fetch_rooms,
    fetch_scene_settings,
    init_db,
    update_appliance_layout,
    update_appliance_style,
    update_room_color,
    update_room_layout,
    update_room_texture,
    update_room_texture_mode,
    update_scene_setting,
)
from support import missing_view3d_dependencies


class EnergyTkApp:
    def __init__(self, root: Tk) -> None:
        self.root = root
        self.root.title("Visualizador de Consumo de Energia")
        self.root.geometry("1080x720")
        self.root.minsize(960, 640)

        self.rooms: list[dict] = []
        self.room_var = StringVar()
        self.room_name_var = StringVar()
        self.appliance_name_var = StringVar()
        self.power_var = StringVar()
        self.hours_var = StringVar()
        self.room_x_var = StringVar()
        self.room_z_var = StringVar()
        self.room_width_var = StringVar()
        self.room_depth_var = StringVar()

        self._configure_style()
        self._build_layout()
        self.refresh_all()

    def _configure_style(self) -> None:
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TFrame", background="#f5f7fb")
        style.configure("Card.TFrame", background="#ffffff", relief="solid", borderwidth=1)
        style.configure("TLabel", background="#f5f7fb", foreground="#172033")
        style.configure("Card.TLabel", background="#ffffff", foreground="#172033")
        style.configure("Title.TLabel", font=("Segoe UI", 18, "bold"))
        style.configure("Section.TLabel", font=("Segoe UI", 11, "bold"), background="#ffffff")
        style.configure("TButton", padding=(12, 7))
        style.configure("Treeview", rowheight=28)
        style.configure("Treeview.Heading", font=("Segoe UI", 9, "bold"))

    def _build_layout(self) -> None:
        main = ttk.Frame(self.root, padding=18)
        main.pack(fill="both", expand=True)

        header = ttk.Frame(main)
        header.pack(fill="x", pady=(0, 14))
        ttk.Label(
            header,
            text="Visualizador Interativo de Consumo de Energia",
            style="Title.TLabel",
        ).pack(side="left")
        ttk.Button(header, text="Editar planta", command=self.open_room_layout_editor).pack(
            side="right", padx=(8, 0)
        )
        ttk.Button(header, text="Personalizar 3D", command=self.open_scene_style_editor).pack(
            side="right", padx=(8, 0)
        )
        ttk.Button(header, text="Abrir 3D", command=self.open_3d_view).pack(side="right")

        content = ttk.Frame(main)
        content.pack(fill="both", expand=True)
        content.columnconfigure(0, weight=0)
        content.columnconfigure(1, weight=1)
        content.rowconfigure(0, weight=1)

        forms = ttk.Frame(content, style="Card.TFrame", padding=16)
        forms.grid(row=0, column=0, sticky="ns", padx=(0, 14))

        ttk.Label(forms, text="Cadastrar cômodo", style="Section.TLabel").grid(
            row=0, column=0, columnspan=2, sticky="w", pady=(0, 10)
        )
        ttk.Label(forms, text="Nome", style="Card.TLabel").grid(row=1, column=0, sticky="w")
        ttk.Entry(forms, textvariable=self.room_name_var, width=28).grid(
            row=2, column=0, columnspan=2, sticky="ew", pady=(3, 10)
        )
        ttk.Button(forms, text="Adicionar cômodo", command=self.handle_add_room).grid(
            row=3, column=0, columnspan=2, sticky="ew", pady=(0, 20)
        )

        ttk.Label(forms, text="Cadastrar eletrodoméstico", style="Section.TLabel").grid(
            row=4, column=0, columnspan=2, sticky="w", pady=(0, 10)
        )
        ttk.Label(forms, text="Cômodo", style="Card.TLabel").grid(row=5, column=0, sticky="w")
        self.room_combo = ttk.Combobox(
            forms, textvariable=self.room_var, state="readonly", width=26
        )
        self.room_combo.grid(row=6, column=0, columnspan=2, sticky="ew", pady=(3, 10))

        ttk.Label(forms, text="Eletrodoméstico", style="Card.TLabel").grid(
            row=7, column=0, sticky="w"
        )
        ttk.Entry(forms, textvariable=self.appliance_name_var).grid(
            row=8, column=0, columnspan=2, sticky="ew", pady=(3, 10)
        )

        ttk.Label(forms, text="Potência (W)", style="Card.TLabel").grid(
            row=9, column=0, sticky="w", padx=(0, 8)
        )
        ttk.Label(forms, text="Horas/dia", style="Card.TLabel").grid(row=9, column=1, sticky="w")
        ttk.Entry(forms, textvariable=self.power_var, width=12).grid(
            row=10, column=0, sticky="ew", padx=(0, 8), pady=(3, 10)
        )
        ttk.Entry(forms, textvariable=self.hours_var, width=12).grid(
            row=10, column=1, sticky="ew", pady=(3, 10)
        )

        ttk.Button(forms, text="Adicionar aparelho", command=self.handle_add_appliance).grid(
            row=11, column=0, columnspan=2, sticky="ew"
        )

        tables = ttk.Frame(content)
        tables.grid(row=0, column=1, sticky="nsew")
        tables.rowconfigure(0, weight=3)
        tables.rowconfigure(1, weight=1)
        tables.columnconfigure(0, weight=1)

        appliance_frame = ttk.Frame(tables, style="Card.TFrame", padding=12)
        appliance_frame.grid(row=0, column=0, sticky="nsew", pady=(0, 14))
        appliance_frame.rowconfigure(1, weight=1)
        appliance_frame.columnconfigure(0, weight=1)

        ttk.Label(appliance_frame, text="Eletrodomésticos cadastrados", style="Section.TLabel").grid(
            row=0, column=0, sticky="w", pady=(0, 8)
        )
        ttk.Button(appliance_frame, text="Excluir selecionado", command=self.handle_delete).grid(
            row=0, column=1, sticky="e", pady=(0, 8)
        )
        ttk.Button(appliance_frame, text="Editar aparelho", command=self.open_appliance_editor).grid(
            row=0, column=2, sticky="e", pady=(0, 8), padx=(8, 0)
        )

        self.appliance_tree = ttk.Treeview(
            appliance_frame,
            columns=("room", "name", "watts", "hours", "kwh", "dims"),
            show="headings",
            selectmode="browse",
        )
        for key, label, width, anchor in (
            ("room", "Cômodo", 140, "w"),
            ("name", "Eletrodoméstico", 190, "w"),
            ("watts", "Watts", 90, "center"),
            ("hours", "Horas/dia", 90, "center"),
            ("kwh", "kWh/mês", 100, "center"),
            ("dims", "Dimensoes (m)", 130, "center"),
        ):
            self.appliance_tree.heading(key, text=label)
            self.appliance_tree.column(key, width=width, anchor=anchor)
        self.appliance_tree.grid(row=1, column=0, columnspan=3, sticky="nsew")

        totals_frame = ttk.Frame(tables, style="Card.TFrame", padding=12)
        totals_frame.grid(row=1, column=0, sticky="nsew")
        totals_frame.rowconfigure(1, weight=1)
        totals_frame.columnconfigure(0, weight=1)

        ttk.Label(totals_frame, text="Consumo total por cômodo", style="Section.TLabel").grid(
            row=0, column=0, sticky="w", pady=(0, 8)
        )
        self.total_tree = ttk.Treeview(
            totals_frame,
            columns=("room", "kwh", "level"),
            show="headings",
            height=5,
        )
        for key, label, width, anchor in (
            ("room", "Cômodo", 220, "w"),
            ("kwh", "kWh/mês", 120, "center"),
            ("level", "Nível", 120, "center"),
        ):
            self.total_tree.heading(key, text=label)
            self.total_tree.column(key, width=width, anchor=anchor)
        self.total_tree.grid(row=1, column=0, sticky="nsew")

    def refresh_all(self) -> None:
        self.refresh_rooms()
        self.refresh_tables()

    def refresh_rooms(self) -> None:
        self.rooms = fetch_rooms()
        names = [room["name"] for room in self.rooms]
        self.room_combo["values"] = names
        if names and self.room_var.get() not in names:
            self.room_var.set(names[0])
        elif not names:
            self.room_var.set("")

    def refresh_tables(self) -> None:
        self.appliance_tree.delete(*self.appliance_tree.get_children())
        for appliance in fetch_appliances():
            self.appliance_tree.insert(
                "",
                "end",
                iid=str(appliance["id"]),
                values=(
                    appliance["room_name"],
                    appliance["name"],
                    f"{appliance['power_watts']:.0f}",
                    f"{appliance['hours_per_day']:.1f}",
                    f"{appliance['monthly_kwh']:.1f}",
                    f"{appliance['width']:.2f} x {appliance['depth']:.2f} x {appliance['height']:.2f}",
                ),
            )

        self.total_tree.delete(*self.total_tree.get_children())
        for total in fetch_room_totals():
            self.total_tree.insert(
                "",
                "end",
                values=(
                    total["room_name"],
                    f"{total['monthly_kwh']:.1f}",
                    consumption_color_name(total["monthly_kwh"]),
                ),
            )

    def handle_add_room(self) -> None:
        try:
            add_room(self.room_name_var.get())
        except ValueError as exc:
            messagebox.showwarning("Cadastro de cômodo", str(exc))
            return

        self.room_name_var.set("")
        self.refresh_all()

    def handle_add_appliance(self) -> None:
        room_name = self.room_var.get()
        room = next((item for item in self.rooms if item["name"] == room_name), None)
        if room is None:
            messagebox.showwarning(
                "Cadastro de eletrodoméstico",
                "Cadastre e selecione um cômodo antes de adicionar aparelhos.",
            )
            return

        try:
            add_appliance(
                room["id"],
                self.appliance_name_var.get(),
                float(self.power_var.get().replace(",", ".")),
                float(self.hours_var.get().replace(",", ".")),
            )
        except ValueError as exc:
            messagebox.showwarning("Cadastro de eletrodoméstico", str(exc))
            return

        self.appliance_name_var.set("")
        self.power_var.set("")
        self.hours_var.set("")
        self.refresh_tables()

    def handle_delete(self) -> None:
        selection = self.appliance_tree.selection()
        if not selection:
            messagebox.showinfo("Excluir", "Selecione um eletrodoméstico para excluir.")
            return
        delete_appliance(int(selection[0]))
        self.refresh_tables()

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

    def open_3d_view(self) -> None:
        if not fetch_rooms():
            messagebox.showinfo(
                "Visualização 3D",
                "Cadastre pelo menos um cômodo para abrir a visualização.",
            )
            return
        missing = missing_view3d_dependencies()
        if missing:
            messagebox.showerror(
                "Dependências ausentes",
                "A visualização 3D precisa destes pacotes:\n\n"
                + ", ".join(missing)
                + "\n\nInstale com:\npython -m pip install -r requirements.txt",
            )
            return

        if VIEW3D_LOG_PATH.exists():
            VIEW3D_LOG_PATH.unlink()

        log_file = VIEW3D_LOG_PATH.open("w", encoding="utf-8")
        process = subprocess.Popen(
            [sys.executable, str(APP_DIR / "main.py"), "--view3d"],
            cwd=APP_DIR,
            stdout=log_file,
            stderr=subprocess.STDOUT,
            creationflags=subprocess.CREATE_NEW_CONSOLE if sys.platform == "win32" else 0,
        )
        log_file.close()
        self.root.after(1800, lambda: self.report_3d_startup_failure(process))

    def report_3d_startup_failure(self, process: subprocess.Popen) -> None:
        exit_code = process.poll()
        if exit_code is None:
            return
        if not VIEW3D_LOG_PATH.exists():
            messagebox.showerror(
                "Erro na visualização 3D",
                "A janela 3D fechou logo apos abrir, mas nenhum log foi gerado.",
            )
            return

        log_text = VIEW3D_LOG_PATH.read_text(encoding="utf-8", errors="replace").strip()
        if exit_code != 0 or "Traceback" in log_text or "Erro ao abrir" in log_text:
            messagebox.showerror(
                "Erro na visualização 3D",
                "A janela 3D fechou logo apos abrir.\n\n"
                f"Detalhes foram salvos em:\n{VIEW3D_LOG_PATH}",
            )


def run_tk_app() -> None:
    init_db()
    root = Tk()
    EnergyTkApp(root)
    root.mainloop()
