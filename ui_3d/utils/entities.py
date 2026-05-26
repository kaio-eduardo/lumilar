from __future__ import annotations


def make_draggable(
    Draggable,
    *,
    model,
    position,
    scale,
    color,
    collider,
    parent,
    plane_direction,
    lock,
    step,
    default_color=None,
    hover_color=None,
    edit_type: str = "",
    room_data: dict | None = None,
    appliance_data: dict | None = None,
    **extra,
):
    entity = Draggable(
        model=model,
        position=position,
        scale=scale,
        color=color,
        collider=collider,
        parent=parent,
        plane_direction=plane_direction,
        lock=lock,
        step=step,
        **extra,
    )
    entity.default_color = default_color or color
    entity.hover_color = hover_color or color
    if edit_type:
        entity.edit_type = edit_type
    if room_data is not None:
        entity.room_data = room_data
        if hasattr(room_data, "register_node"):
            room_data.register_node(edit_type, entity)
    if appliance_data is not None:
        entity.appliance_data = appliance_data
        if hasattr(appliance_data, "register_node"):
            appliance_data.register_node(edit_type, entity)
    return entity


def set_hover_color(entity, hovered_entity) -> None:
    entity.color = entity.hover_color if hovered_entity == entity else entity.default_color


def set_hover_colors(entities, hovered_entity) -> None:
    for entity in entities:
        set_hover_color(entity, hovered_entity)


def any_dragging_entity(entities) -> bool:
    return any(getattr(entity, "dragging", False) for entity in entities)


def set_collision_enabled(entities, enabled: bool) -> None:
    for entity in entities:
        entity.collision = enabled


def set_interaction_enabled(entities, enabled: bool) -> None:
    for entity in entities:
        entity.enabled = enabled
        entity.collision = enabled


def bind_drag_update(entity, callback, view: dict) -> None:
    draggable_update = entity.update

    def update_entity() -> None:
        draggable_update()
        if entity.dragging:
            callback(view)

    entity.update = update_entity
