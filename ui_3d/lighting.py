from __future__ import annotations


def apply_light_mode(
    *,
    light_enabled: bool,
    ambient_light,
    ambient_with_shadows,
    ambient_without_shadows,
    source_light,
    sun,
    direct_light_color,
    disabled_light_color,
    shadow_lit_entities: list,
    shadow_shader,
    no_shadow_shader,
) -> None:
    source_light.enabled = light_enabled
    sun.enabled = light_enabled
    ambient_light.color = (
        ambient_with_shadows if light_enabled else ambient_without_shadows
    )
    source_light.color = direct_light_color if light_enabled else disabled_light_color
    sun.color = direct_light_color if light_enabled else disabled_light_color
    try:
        sun.shadows = light_enabled
    except Exception:
        pass
    for lit_entity in shadow_lit_entities:
        lit_entity.shader = shadow_shader if light_enabled else no_shadow_shader
