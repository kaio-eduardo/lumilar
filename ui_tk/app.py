from __future__ import annotations

from tkinter import StringVar, Tk, messagebox
from tkinter import ttk

from data import (
    add_appliance,
    add_room,
    consumption_color_name,
    delete_appliance,
    fetch_appliances,
    fetch_room_totals,
    fetch_rooms,
)
from ui_tk.editors import EditorDialogsMixin
from ui_tk.view3d_launcher import View3DLauncherMixin


class EnergyTkApp(EditorDialogsMixin, View3DLauncherMixin):
    def __init__(self, root: Tk) -> None:
        self.root = root
        self.root.title("Lumilar")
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
            text="Lumilar",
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
