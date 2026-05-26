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

    def set_node_interaction(self, nodes, enabled: bool) -> None:
        for node in nodes:
            node.enabled = enabled
            node.collision = enabled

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
