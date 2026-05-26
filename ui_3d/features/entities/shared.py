from __future__ import annotations

from collections.abc import Iterator, MutableMapping
from typing import Any


class BaseEntity(MutableMapping[str, Any]):
    """Dict-compatible model with optional scene view/node registration."""

    entity_type = "entity"
    id_key = "id"

    def __init__(self, data: dict[str, Any]) -> None:
        self.data = data
        self.view: dict[str, Any] | None = None
        self.nodes: dict[str, list[Any]] = {}

    @property
    def id(self) -> Any:
        return self.data.get(self.id_key)

    def register_view(self, view: dict[str, Any]) -> dict[str, Any]:
        self.view = view
        return view

    def register_node(self, role: str, node) -> None:
        if role:
            self.nodes.setdefault(role, []).append(node)
        node.scene_entity = self

    def current_view(self, view: dict[str, Any] | None = None) -> dict[str, Any] | None:
        return view or self.view

    def view_nodes(self, view: dict[str, Any] | None, *keys: str) -> tuple[Any, ...]:
        view = self.current_view(view)
        if view is None:
            return ()
        return tuple(view[key] for key in keys if key in view)

    def set_node_interaction(self, nodes, enabled: bool) -> None:
        for node in nodes:
            node.enabled = enabled
            node.collision = enabled

    def set_view_nodes_enabled(
        self, view: dict[str, Any] | None, keys: tuple[str, ...], enabled: bool
    ) -> None:
        for node in self.view_nodes(view, *keys):
            node.enabled = enabled

    def set_view_nodes_collision(
        self, view: dict[str, Any] | None, keys: tuple[str, ...], enabled: bool
    ) -> None:
        for node in self.view_nodes(view, *keys):
            node.collision = enabled

    def set_view_nodes_interaction(
        self, view: dict[str, Any] | None, keys: tuple[str, ...], enabled: bool
    ) -> None:
        self.set_node_interaction(self.view_nodes(view, *keys), enabled)

    def view_node_is_dragging(self, view: dict[str, Any] | None, key: str) -> bool:
        nodes = self.view_nodes(view, key)
        return bool(nodes and getattr(nodes[0], "dragging", False))

    def as_dict(self) -> dict[str, Any]:
        return self.data

    def __getitem__(self, key: str) -> Any:
        return self.data[key]

    def __setitem__(self, key: str, value: Any) -> None:
        self.data[key] = value

    def __delitem__(self, key: str) -> None:
        del self.data[key]

    def __iter__(self) -> Iterator[str]:
        return iter(self.data)

    def __len__(self) -> int:
        return len(self.data)

    def __repr__(self) -> str:
        return f"{self.__class__.__name__}({self.id!r})"
