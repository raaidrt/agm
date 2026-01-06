"""Hierarchical path tree structure for organizing agents."""

from dataclasses import dataclass, field
from typing import Generic, TypeVar

T = TypeVar("T")


@dataclass
class PathNode(Generic[T]):
    """A node in the path tree."""

    name: str
    data: T | None = None  # Agent data if this is an agent node
    children: dict[str, "PathNode[T]"] = field(default_factory=dict)
    parent: "PathNode[T] | None" = None

    @property
    def is_agent(self) -> bool:
        """Return True if this node represents an actual agent."""
        return self.data is not None

    @property
    def full_path(self) -> str:
        """Reconstruct the full path from root."""
        parts: list[str] = []
        node: PathNode[T] | None = self
        while node and node.name:
            parts.append(node.name)
            node = node.parent
        return "/" + "/".join(reversed(parts))

    def get_child(self, name: str) -> "PathNode[T] | None":
        """Get a child node by name."""
        return self.children.get(name)

    def add_child(self, name: str, data: T | None = None) -> "PathNode[T]":
        """Add or get a child node."""
        if name not in self.children:
            self.children[name] = PathNode(name=name, data=data, parent=self)
        elif data is not None:
            self.children[name].data = data
        return self.children[name]

    def sorted_children(self) -> list["PathNode[T]"]:
        """Return children sorted: directories first, then alphabetically."""
        return sorted(
            self.children.values(),
            key=lambda n: (n.is_agent, n.name.lower()),
        )

    def count_agents(self) -> int:
        """Count the total number of agents in this subtree."""
        count = 1 if self.is_agent else 0
        for child in self.children.values():
            count += child.count_agents()
        return count


class PathTree(Generic[T]):
    """Tree structure for organizing agents by path."""

    def __init__(self) -> None:
        """Initialize an empty path tree."""
        self.root: PathNode[T] = PathNode(name="")

    def add_path(self, path: str, data: T) -> PathNode[T]:
        """Add a path to the tree with associated data.

        Args:
            path: The path (e.g., "/feature/auth/login").
            data: Data to associate with the leaf node.

        Returns:
            The leaf node that was created or updated.
        """
        parts = path.strip("/").split("/")
        current = self.root

        for i, part in enumerate(parts):
            is_last = i == len(parts) - 1
            current = current.add_child(part, data if is_last else None)

        return current

    def get_node(self, path: str) -> PathNode[T] | None:
        """Get a node by path.

        Args:
            path: The path to look up.

        Returns:
            The node at the path, or None if not found.
        """
        parts = path.strip("/").split("/")
        current: PathNode[T] | None = self.root

        for part in parts:
            if current is None:
                return None
            current = current.get_child(part)

        return current

    def walk(
        self, node: PathNode[T] | None = None
    ) -> list[tuple[int, PathNode[T]]]:
        """Walk the tree yielding (depth, node) tuples.

        Args:
            node: Starting node. Defaults to root.

        Returns:
            List of (depth, node) tuples in tree order.
        """
        if node is None:
            node = self.root

        result: list[tuple[int, PathNode[T]]] = []

        def _walk(n: PathNode[T], depth: int) -> None:
            result.append((depth, n))
            for child in n.sorted_children():
                _walk(child, depth + 1)

        for child in node.sorted_children():
            _walk(child, 0)

        return result

    def count_agents(self) -> int:
        """Count total number of agents in the tree."""
        return self.root.count_agents()
