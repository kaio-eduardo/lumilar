from __future__ import annotations

import math
import sqlite3
from contextlib import closing

from config import (
    DAYS_PER_MONTH,
    DB_PATH,
    DEFAULT_APPLIANCE_SIZE,
    DEFAULT_APPLIANCE_HEIGHT,
    DEFAULT_MAIN_FLOOR_TEXTURE,
    DEFAULT_TEXTURE_MODE,
    DEFAULT_LIGHT_ENABLED,
    DEFAULT_LIGHT_X,
    DEFAULT_LIGHT_Y,
    DEFAULT_LIGHT_Z,
    DEFAULT_ROOM_COLOR,
    DEFAULT_ROOM_DEPTH,
    DEFAULT_ROOM_SPACING,
    DEFAULT_ROOM_TEXTURE,
    DEFAULT_SKY_COLOR,
    DEFAULT_ROOM_WIDTH,
    LOW_LIMIT_KWH,
    MAX_APPLIANCE_HEIGHT,
    MAX_APPLIANCE_SIZE,
    MEDIUM_LIMIT_KWH,
    MIN_APPLIANCE_SIZE,
    MIN_ROOM_SIZE,
)


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db() -> None:
    with closing(get_connection()) as conn, conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS rooms (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS appliances (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                room_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                power_watts REAL NOT NULL,
                hours_per_day REAL NOT NULL,
                FOREIGN KEY (room_id) REFERENCES rooms(id) ON DELETE CASCADE
            )
            """
        )
        ensure_room_layout_columns(conn)
        ensure_appliance_layout_columns(conn)
        ensure_scene_settings(conn)
        assign_missing_room_layouts(conn)
        assign_missing_appliance_layouts(conn)


def ensure_room_layout_columns(conn: sqlite3.Connection) -> None:
    existing_columns = {
        row[1] for row in conn.execute("PRAGMA table_info(rooms)").fetchall()
    }
    for column in ("x", "z", "width", "depth"):
        if column not in existing_columns:
            conn.execute(f"ALTER TABLE rooms ADD COLUMN {column} REAL")
    if "color" not in existing_columns:
        conn.execute("ALTER TABLE rooms ADD COLUMN color TEXT")
    if "floor_texture" not in existing_columns:
        conn.execute("ALTER TABLE rooms ADD COLUMN floor_texture TEXT")
    if "floor_texture_mode" not in existing_columns:
        conn.execute("ALTER TABLE rooms ADD COLUMN floor_texture_mode TEXT")


def ensure_appliance_layout_columns(conn: sqlite3.Connection) -> None:
    existing_columns = {
        row[1] for row in conn.execute("PRAGMA table_info(appliances)").fetchall()
    }
    for column in ("x", "z", "size"):
        if column not in existing_columns:
            conn.execute(f"ALTER TABLE appliances ADD COLUMN {column} REAL")
    if "width" not in existing_columns:
        conn.execute("ALTER TABLE appliances ADD COLUMN width REAL")
    if "depth" not in existing_columns:
        conn.execute("ALTER TABLE appliances ADD COLUMN depth REAL")
    if "height" not in existing_columns:
        conn.execute("ALTER TABLE appliances ADD COLUMN height REAL")
    if "color" not in existing_columns:
        conn.execute("ALTER TABLE appliances ADD COLUMN color TEXT")
    if "side_texture" not in existing_columns:
        conn.execute("ALTER TABLE appliances ADD COLUMN side_texture TEXT")
    if "side_texture_mode" not in existing_columns:
        conn.execute("ALTER TABLE appliances ADD COLUMN side_texture_mode TEXT")


def ensure_scene_settings(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS scene_settings (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        )
        """
    )
    defaults = {
        "main_floor_texture": DEFAULT_MAIN_FLOOR_TEXTURE,
        "main_floor_texture_mode": DEFAULT_TEXTURE_MODE,
        "sky_color": DEFAULT_SKY_COLOR,
        "light_enabled": DEFAULT_LIGHT_ENABLED,
        "light_x": DEFAULT_LIGHT_X,
        "light_y": DEFAULT_LIGHT_Y,
        "light_z": DEFAULT_LIGHT_Z,
    }
    for key, value in defaults.items():
        conn.execute(
            """
            INSERT OR IGNORE INTO scene_settings (key, value)
            VALUES (?, ?)
            """,
            (key, value),
        )


def default_layout_for_index(index: int) -> tuple[float, float, float, float]:
    columns = 3
    row = index // columns
    col = index % columns
    x = (col - (columns - 1) / 2) * DEFAULT_ROOM_SPACING
    z = row * DEFAULT_ROOM_SPACING
    return (x, z, DEFAULT_ROOM_WIDTH, DEFAULT_ROOM_DEPTH)


def assign_missing_room_layouts(conn: sqlite3.Connection) -> None:
    rows = conn.execute(
        "SELECT id, x, z, width, depth, color, floor_texture, floor_texture_mode FROM rooms ORDER BY id"
    ).fetchall()
    for index, row in enumerate(rows):
        room_id = row[0]
        default_x, default_z, default_width, default_depth = default_layout_for_index(index)
        conn.execute(
            """
            UPDATE rooms
            SET x = COALESCE(x, ?),
                z = COALESCE(z, ?),
                width = COALESCE(width, ?),
                depth = COALESCE(depth, ?),
                color = COALESCE(color, ?),
                floor_texture = COALESCE(floor_texture, ?),
                floor_texture_mode = COALESCE(floor_texture_mode, ?)
            WHERE id = ?
            """,
            (
                default_x,
                default_z,
                default_width,
                default_depth,
                DEFAULT_ROOM_COLOR,
                DEFAULT_ROOM_TEXTURE,
                DEFAULT_TEXTURE_MODE,
                room_id,
            ),
        )


def default_appliance_layouts(
    count: int, room_width: float, room_depth: float
) -> list[tuple[float, float, float, float, float]]:
    if count <= 0:
        return []

    columns = max(1, math.ceil(math.sqrt(count)))
    rows = max(1, math.ceil(count / columns))
    usable_width = max(0.2, room_width - DEFAULT_APPLIANCE_SIZE)
    usable_depth = max(0.2, room_depth - DEFAULT_APPLIANCE_SIZE)
    layouts = []
    for index in range(count):
        row = index // columns
        column = index % columns
        x = 0.0 if columns == 1 else -usable_width / 2 + usable_width * column / (columns - 1)
        z = 0.0 if rows == 1 else -usable_depth / 2 + usable_depth * row / (rows - 1)
        layouts.append(
            (
                x,
                z,
                DEFAULT_APPLIANCE_SIZE,
                DEFAULT_APPLIANCE_SIZE,
                DEFAULT_APPLIANCE_HEIGHT,
            )
        )
    return layouts


def assign_missing_appliance_layouts(conn: sqlite3.Connection) -> None:
    rooms = conn.execute("SELECT id, width, depth FROM rooms ORDER BY id").fetchall()
    for room_id, room_width, room_depth in rooms:
        appliances = conn.execute(
            """
            SELECT id, x, z, size, width, depth, height
            FROM appliances
            WHERE room_id = ?
            ORDER BY id
            """,
            (room_id,),
        ).fetchall()
        defaults = default_appliance_layouts(len(appliances), float(room_width), float(room_depth))
        for index, appliance in enumerate(appliances):
            appliance_id, x, z, size, width, depth, height = appliance
            if None not in (x, z, width, depth, height):
                continue
            default_x, default_z, default_width, _default_depth, default_height = defaults[index]
            legacy_size = float(size) if size is not None else DEFAULT_APPLIANCE_SIZE
            conn.execute(
                """
                UPDATE appliances
                SET x = COALESCE(x, ?),
                    z = COALESCE(z, ?),
                    size = COALESCE(size, ?),
                    width = COALESCE(width, ?),
                    depth = COALESCE(depth, ?),
                    height = COALESCE(height, ?)
                WHERE id = ?
                """,
                (
                    default_x,
                    default_z,
                    default_width,
                    legacy_size,
                    legacy_size,
                    default_height,
                    appliance_id,
                ),
            )


def monthly_kwh(power_watts: float, hours_per_day: float) -> float:
    return power_watts * hours_per_day * DAYS_PER_MONTH / 1000


def add_room(name: str) -> None:
    room_name = name.strip()
    if not room_name:
        raise ValueError("Informe o nome do cômodo.")

    with closing(get_connection()) as conn, conn:
        try:
            room_count = conn.execute("SELECT COUNT(*) FROM rooms").fetchone()[0]
            x, z, width, depth = default_layout_for_index(room_count)
            conn.execute(
                """
                INSERT INTO rooms (name, x, z, width, depth, color, floor_texture)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (room_name, x, z, width, depth, DEFAULT_ROOM_COLOR, DEFAULT_ROOM_TEXTURE),
            )
        except sqlite3.IntegrityError as exc:
            raise ValueError("Este cômodo já está cadastrado.") from exc


def update_room_layout(
    room_id: int, x: float, z: float, width: float, depth: float
) -> None:
    if width < MIN_ROOM_SIZE:
        raise ValueError(f"A largura deve ser pelo menos {MIN_ROOM_SIZE:.1f}.")
    if depth < MIN_ROOM_SIZE:
        raise ValueError(f"A profundidade deve ser pelo menos {MIN_ROOM_SIZE:.1f}.")
    with closing(get_connection()) as conn, conn:
        conn.execute(
            """
            UPDATE rooms
            SET x = ?, z = ?, width = ?, depth = ?
            WHERE id = ?
            """,
            (x, z, width, depth, room_id),
        )


def update_room_color(room_id: int, room_color: str) -> None:
    if not room_color.startswith("#") or len(room_color) != 7:
        raise ValueError("A cor deve estar no formato #RRGGBB.")
    with closing(get_connection()) as conn, conn:
        conn.execute(
            """
            UPDATE rooms
            SET color = ?
            WHERE id = ?
            """,
            (room_color, room_id),
        )


def update_room_texture(room_id: int, floor_texture: str) -> None:
    with closing(get_connection()) as conn, conn:
        conn.execute(
            """
            UPDATE rooms
            SET floor_texture = ?
            WHERE id = ?
            """,
            (floor_texture.strip(), room_id),
        )


def validate_texture_mode(texture_mode: str) -> str:
    texture_mode = (texture_mode or DEFAULT_TEXTURE_MODE).strip().lower()
    if texture_mode not in {"repeat", "stretch"}:
        raise ValueError("O modo da textura deve ser repeat ou stretch.")
    return texture_mode


def update_room_texture_mode(room_id: int, texture_mode: str) -> None:
    texture_mode = validate_texture_mode(texture_mode)
    with closing(get_connection()) as conn, conn:
        conn.execute(
            """
            UPDATE rooms
            SET floor_texture_mode = ?
            WHERE id = ?
            """,
            (texture_mode, room_id),
        )


def fetch_scene_settings() -> dict[str, str]:
    defaults = {
        "main_floor_texture": DEFAULT_MAIN_FLOOR_TEXTURE,
        "main_floor_texture_mode": DEFAULT_TEXTURE_MODE,
        "sky_color": DEFAULT_SKY_COLOR,
        "light_enabled": DEFAULT_LIGHT_ENABLED,
        "light_x": DEFAULT_LIGHT_X,
        "light_y": DEFAULT_LIGHT_Y,
        "light_z": DEFAULT_LIGHT_Z,
    }
    with closing(get_connection()) as conn, conn:
        ensure_scene_settings(conn)
        rows = conn.execute("SELECT key, value FROM scene_settings").fetchall()
    settings = defaults.copy()
    settings.update({row[0]: row[1] for row in rows})
    return settings


def update_scene_setting(key: str, value: str) -> None:
    allowed_keys = {
        "main_floor_texture",
        "main_floor_texture_mode",
        "sky_color",
        "light_enabled",
        "light_x",
        "light_y",
        "light_z",
    }
    if key not in allowed_keys:
        raise ValueError("Configuracao de cena desconhecida.")
    if key == "sky_color" and (not value.startswith("#") or len(value) != 7):
        raise ValueError("A cor do ceu deve estar no formato #RRGGBB.")
    if key == "main_floor_texture_mode":
        value = validate_texture_mode(value)
    if key == "light_enabled" and value not in {"0", "1"}:
        raise ValueError("A luz deve ser 0 ou 1.")
    if key in {"light_x", "light_y", "light_z"}:
        try:
            float(value)
        except ValueError as exc:
            raise ValueError("A posicao da luz deve ser numerica.") from exc
    with closing(get_connection()) as conn, conn:
        conn.execute(
            """
            INSERT INTO scene_settings (key, value)
            VALUES (?, ?)
            ON CONFLICT(key) DO UPDATE SET value = excluded.value
            """,
            (key, value.strip()),
        )


def update_appliance_layout(
    appliance_id: int,
    x: float,
    z: float,
    width: float,
    depth: float,
    height: float,
) -> None:
    for label, value, maximum in (
        ("largura", width, MAX_APPLIANCE_SIZE),
        ("comprimento", depth, MAX_APPLIANCE_SIZE),
        ("altura", height, MAX_APPLIANCE_HEIGHT),
    ):
        if value < MIN_APPLIANCE_SIZE:
            raise ValueError(f"A {label} deve ser pelo menos {MIN_APPLIANCE_SIZE:.2f} m.")
        if value > maximum:
            raise ValueError(f"A {label} deve ser no maximo {maximum:.2f} m.")
    with closing(get_connection()) as conn, conn:
        conn.execute(
            """
            UPDATE appliances
            SET x = ?, z = ?, size = ?, width = ?, depth = ?, height = ?
            WHERE id = ?
            """,
            (x, z, max(width, depth), width, depth, height, appliance_id),
        )


def update_appliance_style(
    appliance_id: int, appliance_color: str, side_texture: str, side_texture_mode: str = DEFAULT_TEXTURE_MODE
) -> None:
    side_texture_mode = validate_texture_mode(side_texture_mode)
    if appliance_color and (
        not appliance_color.startswith("#") or len(appliance_color) != 7
    ):
        raise ValueError("A cor do aparelho deve estar no formato #RRGGBB.")
    with closing(get_connection()) as conn, conn:
        conn.execute(
            """
            UPDATE appliances
            SET color = ?, side_texture = ?, side_texture_mode = ?
            WHERE id = ?
            """,
            (appliance_color, side_texture.strip(), side_texture_mode, appliance_id),
        )


def update_appliance_usage(appliance_id: int, power_watts: float, hours_per_day: float) -> None:
    if power_watts <= 0:
        raise ValueError("A potencia deve ser maior que zero.")
    if hours_per_day < 0 or hours_per_day > 24:
        raise ValueError("O tempo de uso diario deve estar entre 0 e 24 horas.")
    with closing(get_connection()) as conn, conn:
        conn.execute(
            """
            UPDATE appliances
            SET power_watts = ?, hours_per_day = ?
            WHERE id = ?
            """,
            (power_watts, hours_per_day, appliance_id),
        )


def add_appliance(
    room_id: int, name: str, power_watts: float, hours_per_day: float
) -> None:
    appliance_name = name.strip()
    if not appliance_name:
        raise ValueError("Informe o nome do eletrodoméstico.")
    if power_watts <= 0:
        raise ValueError("A potência deve ser maior que zero.")
    if hours_per_day < 0 or hours_per_day > 24:
        raise ValueError("O tempo de uso diário deve estar entre 0 e 24 horas.")

    with closing(get_connection()) as conn, conn:
        room = conn.execute(
            "SELECT width, depth FROM rooms WHERE id = ?", (room_id,)
        ).fetchone()
        count = conn.execute(
            "SELECT COUNT(*) FROM appliances WHERE room_id = ?", (room_id,)
        ).fetchone()[0]
        if room:
            default_x, default_z, default_width, default_depth, default_height = default_appliance_layouts(
                count + 1, float(room[0]), float(room[1])
            )[-1]
        else:
            default_x, default_z, default_width, default_depth, default_height = (
                0.0,
                0.0,
                DEFAULT_APPLIANCE_SIZE,
                DEFAULT_APPLIANCE_SIZE,
                DEFAULT_APPLIANCE_HEIGHT,
            )
        conn.execute(
            """
            INSERT INTO appliances (
                room_id, name, power_watts, hours_per_day, x, z, size, width, depth, height, color, side_texture, side_texture_mode
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                room_id,
                appliance_name,
                power_watts,
                hours_per_day,
                default_x,
                default_z,
                max(default_width, default_depth),
                default_width,
                default_depth,
                default_height,
                "",
                "",
                DEFAULT_TEXTURE_MODE,
            ),
        )


def delete_appliance(appliance_id: int) -> None:
    with closing(get_connection()) as conn, conn:
        conn.execute("DELETE FROM appliances WHERE id = ?", (appliance_id,))


def fetch_rooms() -> list[dict]:
    with closing(get_connection()) as conn:
        rows = conn.execute(
            """
            SELECT id, name, x, z, width, depth, color, floor_texture, floor_texture_mode
            FROM rooms
            ORDER BY name
            """
        ).fetchall()
    return [
        {
            "id": row[0],
            "name": row[1],
            "x": float(row[2]),
            "z": float(row[3]),
            "width": float(row[4]),
            "depth": float(row[5]),
            "color": row[6] or DEFAULT_ROOM_COLOR,
            "floor_texture": row[7] or DEFAULT_ROOM_TEXTURE,
            "floor_texture_mode": row[8] or DEFAULT_TEXTURE_MODE,
        }
        for row in rows
    ]


def fetch_appliances() -> list[dict]:
    with closing(get_connection()) as conn:
        rows = conn.execute(
            """
            SELECT
                appliances.id,
                appliances.room_id,
                rooms.name AS room_name,
                appliances.name,
                appliances.power_watts,
                appliances.hours_per_day,
                appliances.x,
                appliances.z,
                appliances.size,
                appliances.width,
                appliances.depth,
                appliances.height,
                appliances.color,
                appliances.side_texture,
                appliances.side_texture_mode
            FROM appliances
            JOIN rooms ON rooms.id = appliances.room_id
            ORDER BY rooms.name, appliances.name
            """
        ).fetchall()

    return [
        {
            "id": row[0],
            "room_id": row[1],
            "room_name": row[2],
            "name": row[3],
            "power_watts": row[4],
            "hours_per_day": row[5],
            "x": float(row[6]),
            "z": float(row[7]),
            "size": float(row[8] or DEFAULT_APPLIANCE_SIZE),
            "width": float(row[9] or row[8] or DEFAULT_APPLIANCE_SIZE),
            "depth": float(row[10] or row[8] or DEFAULT_APPLIANCE_SIZE),
            "height": float(row[11] or DEFAULT_APPLIANCE_HEIGHT),
            "color": row[12] or "",
            "side_texture": row[13] or "",
            "side_texture_mode": row[14] or DEFAULT_TEXTURE_MODE,
            "monthly_kwh": monthly_kwh(row[4], row[5]),
        }
        for row in rows
    ]


def fetch_room_totals() -> list[dict]:
    rooms = fetch_rooms()
    if not rooms:
        return []

    try:
        import pandas as pd
    except ImportError:
        return _fetch_room_totals_without_pandas()

    with closing(get_connection()) as conn:
        appliances_df = pd.read_sql_query(
            """
            SELECT
                rooms.id AS room_id,
                rooms.name AS room_name,
                appliances.power_watts,
                appliances.hours_per_day
            FROM rooms
            LEFT JOIN appliances ON appliances.room_id = rooms.id
            """,
            conn,
        )

    appliances_df["monthly_kwh"] = (
        appliances_df["power_watts"].fillna(0)
        * appliances_df["hours_per_day"].fillna(0)
        * DAYS_PER_MONTH
        / 1000
    )
    totals = (
        appliances_df.groupby(["room_id", "room_name"], as_index=False)["monthly_kwh"]
        .sum()
        .sort_values("room_name")
    )

    return [
        {"room_id": int(row.room_id), "room_name": row.room_name, "monthly_kwh": float(row.monthly_kwh)}
        for row in totals.itertuples(index=False)
    ]


def _fetch_room_totals_without_pandas() -> list[dict]:
    with closing(get_connection()) as conn:
        rows = conn.execute(
            """
            SELECT
                rooms.id,
                rooms.name,
                COALESCE(SUM(appliances.power_watts * appliances.hours_per_day * ? / 1000), 0)
            FROM rooms
            LEFT JOIN appliances ON appliances.room_id = rooms.id
            GROUP BY rooms.id, rooms.name
            ORDER BY rooms.name
            """,
            (DAYS_PER_MONTH,),
        ).fetchall()

    return [
        {"room_id": row[0], "room_name": row[1], "monthly_kwh": float(row[2])}
        for row in rows
    ]


def appliance_breakdown_by_room() -> dict[int, list[str]]:
    appliances = fetch_appliances()
    with closing(get_connection()) as conn:
        room_ids = {
            row[1]: row[0]
            for row in conn.execute("SELECT id, name FROM rooms ORDER BY name").fetchall()
        }

    breakdown: dict[int, list[str]] = {room_id: [] for room_id in room_ids.values()}
    for appliance in appliances:
        room_id = room_ids.get(appliance["room_name"])
        if room_id is None:
            continue
        breakdown[room_id].append(
            f"{appliance['name']}: {appliance['monthly_kwh']:.1f} kWh/mês"
        )
    return breakdown


def consumption_color_name(kwh: float) -> str:
    if kwh < LOW_LIMIT_KWH:
        return "Baixo"
    if kwh <= MEDIUM_LIMIT_KWH:
        return "Médio"
    return "Alto"
