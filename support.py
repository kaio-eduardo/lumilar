from __future__ import annotations

import importlib.util
import traceback

from config import VIEW3D_LOG_PATH, VIEW3D_REQUIRED_PACKAGES


def missing_view3d_dependencies() -> list[str]:
    return [
        package
        for package in VIEW3D_REQUIRED_PACKAGES
        if importlib.util.find_spec(package) is None
    ]


def write_view3d_error(exc: BaseException) -> None:
    VIEW3D_LOG_PATH.write_text(
        "Erro ao abrir a visualizacao 3D:\n\n"
        + "".join(traceback.format_exception(type(exc), exc, exc.__traceback__)),
        encoding="utf-8",
    )