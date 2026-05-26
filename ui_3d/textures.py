from __future__ import annotations

from pathlib import Path
from typing import Callable


def resolve_texture(value: str, load_texture: Callable):
    value = (value or "").strip()
    if not value:
        return None
    path = Path(value).expanduser()
    if path.is_file():
        try:
            return load_texture(path.name, folder=path.parent, use_cache=False)
        except Exception:
            return None
    try:
        return load_texture(value)
    except Exception:
        return None


def set_entity_texture(entity, value: str, load_texture: Callable, failed_textures: set[str]) -> None:
    value = (value or "").strip()
    current_scale = tuple(entity.texture_scale)
    if value in failed_textures:
        entity.texture = None
        return
    texture = resolve_texture(value, load_texture)
    if value and texture is None:
        failed_textures.add(value)
        entity.texture = None
        return
    try:
        entity.texture = texture
        if texture is not None:
            texture.repeat = True
            entity.texture_scale = current_scale
    except Exception:
        if value:
            failed_textures.add(value)
        entity.texture = None
