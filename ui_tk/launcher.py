from __future__ import annotations

from tkinter import Tk

from data import init_db
from ui_tk.app import EnergyTkApp


def run_tk_app() -> None:
    init_db()
    root = Tk()
    EnergyTkApp(root)
    root.mainloop()
