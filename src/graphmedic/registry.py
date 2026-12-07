"""Blender node types recorded from release notes and node declarations.

The 4.5.14 catalog still decides domain, emptiness, and realize checks.
This registry only says whether a node id and socket are known for a
Blender major.minor. An experimental entry is expected in a version and
is not treated as released.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from functools import lru_cache
from importlib import resources
from typing import Any


def _pair(value: list[int] | tuple[int, ...] | None) -> tuple[int, int] | None:
    if not value:
        return None
    if len(value) < 2:
        raise ValueError(f"version {value!r} needs a major and a minor component")
    return (int(value[0]), int(value[1]))


def _minor(version: tuple[int, ...] | None) -> tuple[int, int] | None:
    if version is None or len(version) < 2:
        return None
    return (int(version[0]), int(version[1]))


@dataclass(frozen=True)
class SocketSpec:
    name: str
    direction: str
    data_type: str
    identifier: str | None = None
    structure: str | None = None
    since: tuple[int, int] | None = None
    status: str = "released"
    expected: tuple[int, int] | None = None
    previous_name: str | None = None
    availability: str | None = None

    @property
    def key(self) -> str:
        return self.identifier or self.name

    def released_in(self, version: tuple[int, ...]) -> bool:
        if self.status != "released":
            return False
        current = _minor(version)
        if current is None:
            return False
        if self.since is not None and current < self.since:
            return False
        return True

    def expected_in(self, version: tuple[int, ...]) -> bool:
        current = _minor(version)
        return self.status == "experimental" and current is not None and self.expected == current

    def names(self) -> set[str]:
        found = {self.key, self.name}
        if self.previous_name:
            found.add(self.previous_name)
        return found


@dataclass(frozen=True)
class MenuChoice:
    socket: str
    token: str
    label: str
    since: tuple[int, int] | None = None

    def present_in(self, version: tuple[int, ...]) -> bool:
        current = _minor(version)
        if current is None:
            return False
        return self.since is None or current >= self.since


@dataclass(frozen=True)
class NodeSpec:
    id: str
    name: str
    category: str
    status: str
    introduced: tuple[int, int] | None
    expected: tuple[int, int] | None
    coverage: str
    sockets: tuple[SocketSpec, ...]
    menus: tuple[MenuChoice, ...]
    sources: tuple[str, ...]
    notes: str
    trees: tuple[str, ...]

    def released_in(self, version: tuple[int, ...]) -> bool:
        if self.status != "released":
            return False
        current = _minor(version)
        if current is None:
            return False
        if self.introduced is not None and current < self.introduced:
            return False
        return True

    def expected_in(self, version: tuple[int, ...]) -> bool:
        current = _minor(version)
        return self.status == "experimental" and current is not None and self.expected == current

    def socket(self, name: str, direction: str | None = None) -> SocketSpec | None:
        return next(
            (
                item
                for item in self.sockets
                if item.name == name and (direction is None or item.direction == direction)
            ),
            None,
        )


@dataclass(frozen=True)
class NodeRegistry:
    nodes: tuple[NodeSpec, ...]

    def get(self, node_id: str) -> NodeSpec | None:
        return next((item for item in self.nodes if item.id == node_id), None)

    def classify(self, node_id: str, version: tuple[int, ...] | None) -> str:
        """known, experimental, unavailable, or unlisted.

        unavailable means the id is registered for some other version.
        unlisted means this registry does not claim the id at all.
        """
        node = self.get(node_id)
        if node is None:
            return "unlisted"
        if _minor(version) is None:
            return "unchecked"
        if node.expected_in(version):
            return "experimental"
        if node.released_in(version):
            return "known"
        return "unavailable"


def _socket_from(data: dict[str, Any]) -> SocketSpec:
    return SocketSpec(
        name=data["name"],
        direction=data["direction"],
        data_type=data["data_type"],
        identifier=data.get("identifier"),
        structure=data.get("structure"),
        since=_pair(data.get("since")),
        status=data.get("status", "released"),
        expected=_pair(data.get("expected")),
        previous_name=data.get("previous_name"),
        availability=data.get("availability"),
    )


def _node_from(data: dict[str, Any]) -> NodeSpec:
    return NodeSpec(
        id=data["id"],
        name=data["name"],
        category=data["category"],
        status=data.get("status", "released"),
        introduced=_pair(data.get("introduced")),
        expected=_pair(data.get("expected")),
        coverage=data.get("coverage", "declare"),
        sockets=tuple(_socket_from(item) for item in data.get("sockets") or ()),
        menus=tuple(
            MenuChoice(item["socket"], item["token"], item["label"], _pair(item.get("since")))
            for item in data.get("menus") or ()
        ),
        sources=tuple(data.get("sources") or ()),
        notes=data.get("notes") or "",
        trees=tuple(data.get("trees") or ()),
    )


def validate_registry(registry: NodeRegistry | None = None) -> list[str]:
    """Structural problems. An empty list means the entries are well formed."""
    registry = registry if registry is not None else load_registry()
    problems: list[str] = []
    seen: set[str] = set()
    for node in registry.nodes:
        if not node.id or not node.name:
            problems.append(f"{node.id!r} is missing an id or a name")
        if node.id in seen:
            problems.append(f"duplicate {node.id}")
        seen.add(node.id)
        if node.status not in ("released", "experimental"):
            problems.append(f"{node.id} has status {node.status}")
        if node.status == "experimental":
            if node.expected is None:
                problems.append(f"{node.id} is experimental without an expected version")
            if node.introduced is not None:
                problems.append(f"{node.id} is experimental and also has an introduced version")
        elif node.expected is not None:
            problems.append(f"{node.id} is released and also has an expected version")
        if node.coverage not in ("declare", "changes", "availability", "partial"):
            problems.append(f"{node.id} has coverage {node.coverage}")
        if not node.sources:
            problems.append(f"{node.id} has no source")
        identifiers: set[tuple[str, str]] = set()
        names = {item.name for item in node.sockets}
        for socket in node.sockets:
            if not socket.name or socket.direction not in ("input", "output") or not socket.data_type:
                problems.append(f"{node.id} has a socket without a name, direction, or type")
            if socket.status not in ("released", "experimental"):
                problems.append(f"{node.id} socket {socket.name} has status {socket.status}")
            if socket.status == "experimental" and socket.expected is None:
                problems.append(f"{node.id} socket {socket.name} is experimental without an expected version")
            marker = (socket.direction, socket.key)
            if marker in identifiers:
                problems.append(f"{node.id} repeats {socket.direction} {socket.key}")
            identifiers.add(marker)
        for choice in node.menus:
            if choice.socket not in names:
                problems.append(f"{node.id} menu {choice.token} is on unknown socket {choice.socket}")
            if not choice.token or not choice.label:
                problems.append(f"{node.id} has an empty menu token or label")
    return problems


def socket_status(node: NodeSpec, direction: str, identifier: str, version: tuple[int, ...] | None) -> str:
    """known, experimental, unavailable, or unlisted for one serialized socket."""
    if _minor(version) is None:
        return "unchecked"
    matched: SocketSpec | None = None
    for socket in node.sockets:
        if socket.direction == direction and identifier in socket.names():
            matched = socket
            break
    if matched is None:
        return "unlisted"
    if matched.expected_in(version):
        return "experimental"
    if matched.released_in(version):
        return "known"
    return "unavailable"


def recognise(
    host: str,
    version: tuple[int, ...] | None,
    nodes: list[tuple[str, str, list[tuple[str, str]]]],
    registry: NodeRegistry | None = None,
) -> dict[str, Any]:
    """Classify registered nodes on one graph.

    nodes is (node id, node type, [(direction, socket identifier), ...]).
    Types this registry does not list are omitted. They are not reported
    as unknown, because the file is not a complete historical catalog.
    """
    registry = registry if registry is not None else load_registry()
    unknown_nodes: list[str] = []
    experimental_nodes: list[str] = []
    unknown_sockets: list[dict[str, str]] = []
    checked = host == "blender" and _minor(version) is not None
    if not checked:
        return {
            "checked": False,
            "unknown_nodes": [],
            "experimental_nodes": [],
            "unknown_sockets": [],
        }
    seen_unknown: set[str] = set()
    seen_experimental: set[str] = set()
    for node_id, node_type, sockets in nodes:
        spec = registry.get(node_type)
        if spec is None:
            continue
        kind = registry.classify(node_type, version)
        if kind == "unavailable" and node_type not in seen_unknown:
            seen_unknown.add(node_type)
            unknown_nodes.append(node_type)
        elif kind == "experimental" and node_type not in seen_experimental:
            seen_experimental.add(node_type)
            experimental_nodes.append(node_type)
        if kind == "unavailable":
            continue
        for direction, identifier in sockets:
            if identifier == "__extend__":
                continue
            state = socket_status(spec, direction, identifier, version)
            if state == "unavailable" or (state == "unlisted" and spec.coverage == "declare"):
                unknown_sockets.append(
                    {"node_id": node_id, "node_type": node_type, "socket": identifier, "direction": direction}
                )
    unknown_nodes.sort()
    experimental_nodes.sort()
    unknown_sockets.sort(key=lambda item: (item["node_type"], item["node_id"], item["direction"], item["socket"]))
    return {
        "checked": True,
        "unknown_nodes": unknown_nodes,
        "experimental_nodes": experimental_nodes,
        "unknown_sockets": unknown_sockets,
    }


@lru_cache(maxsize=1)
def load_registry() -> NodeRegistry:
    raw = resources.files("graphmedic").joinpath("data/node-registry.json").read_text(encoding="utf-8")
    payload = json.loads(raw)
    return NodeRegistry(tuple(_node_from(item) for item in payload["nodes"]))
