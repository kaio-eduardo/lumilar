from __future__ import annotations

import argparse

from config import VIEW3D_LOG_PATH
from data import init_db
from support import write_view3d_error
from tk_app import run_tk_app
from view3d import run_3d_view


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Lumilar: visualizador interativo de consumo de energia por ambiente."
    )
    parser.add_argument(
        "--view3d",
        action="store_true",
        help="Abre a visualizacao 3D com os dados salvos no SQLite.",
    )
    return parser.parse_args()


def main() -> None:
    init_db()
    args = parse_args()
    if args.view3d:
        try:
            run_3d_view()
        except Exception as exc:
            write_view3d_error(exc)
            print(f"Erro ao abrir a visualizacao 3D. Veja: {VIEW3D_LOG_PATH}")
            raise SystemExit(1) from exc
    else:
        run_tk_app()


if __name__ == "__main__":
    main()
