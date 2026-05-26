from __future__ import annotations

import subprocess
import sys
from tkinter import messagebox

from config import APP_DIR, VIEW3D_LOG_PATH
from data import fetch_rooms
from support import missing_view3d_dependencies


class View3DLauncherMixin:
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

