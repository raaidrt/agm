"""Custom tree widget for displaying agent hierarchy."""

from rich.text import Text
from textual.widgets import Tree
from textual.widgets.tree import TreeNode

from agm.core.path_tree import PathNode, PathTree
from agm.models.agent import Agent, AgentStatus


class AgentTreeData:
    """Data associated with tree nodes."""

    def __init__(self, path_node: PathNode[Agent] | None = None) -> None:
        """Initialize tree node data.

        Args:
            path_node: The PathNode from the path tree.
        """
        self.path_node = path_node

    @property
    def is_agent(self) -> bool:
        """Return True if this node represents an actual agent."""
        return self.path_node is not None and self.path_node.is_agent

    @property
    def agent(self) -> Agent | None:
        """Get the Agent data if this is an agent node."""
        if self.path_node:
            return self.path_node.data
        return None

    @property
    def path(self) -> str:
        """Get the full path of this node."""
        if self.path_node:
            return self.path_node.full_path
        return ""


class AgentTree(Tree[AgentTreeData]):
    """Custom tree widget for displaying agent hierarchy."""

    DEFAULT_CSS = """
    AgentTree {
        height: 1fr;
        scrollbar-gutter: stable;
    }

    AgentTree:focus {
        border: double $accent;
    }
    """

    def __init__(self, **kwargs) -> None:
        """Initialize the agent tree widget."""
        super().__init__("Agents", **kwargs)
        self.show_root = False
        self.guide_depth = 3

    def load_from_path_tree(self, path_tree: PathTree[Agent]) -> None:
        """Load the tree from a PathTree structure.

        Args:
            path_tree: The PathTree containing agents.
        """
        self.clear()
        self._build_tree(self.root, path_tree.root)

    def _build_tree(
        self,
        tree_node: TreeNode[AgentTreeData],
        path_node: PathNode[Agent],
    ) -> None:
        """Recursively build the tree.

        Args:
            tree_node: The current Textual tree node.
            path_node: The current path tree node.
        """
        for child in path_node.sorted_children():
            label = self._format_label(child)
            data = AgentTreeData(child)

            if child.children:
                # Has children - add as expandable
                new_node = tree_node.add(label, data=data, expand=True)
                self._build_tree(new_node, child)
            else:
                # Leaf node
                tree_node.add_leaf(label, data=data)

    def _format_label(self, path_node: PathNode[Agent]) -> Text:
        """Format the label for a path node.

        Args:
            path_node: The path node to format.

        Returns:
            A Rich Text object with the formatted label.
        """
        text = Text()

        if path_node.is_agent:
            agent: Agent = path_node.data  # type: ignore
            # Show agent with status indicator
            status_styles = {
                AgentStatus.ACTIVE: ("green", "bold"),
                AgentStatus.STOPPED: ("yellow", ""),
                AgentStatus.ARCHIVED: ("bright_black", "italic"),
            }
            color, style = status_styles.get(agent.status, ("white", ""))

            # Icon based on status
            icon = "\u25cf" if agent.status == AgentStatus.ACTIVE else "\u25cb"
            text.append(f"{icon} ", style=color)
            text.append(path_node.name, style=f"{color} {style}".strip())

            if agent.name and agent.name != path_node.name:
                text.append(f" ({agent.name})", style="italic dim")
        else:
            # Directory node
            text.append("\U0001f4c1 ", style="dim")
            text.append(path_node.name, style="bold")
            # Show count of agents in this folder
            count = path_node.count_agents()
            if count > 0:
                text.append(f" [{count}]", style="dim")

        return text

    def get_selected_agent(self) -> Agent | None:
        """Get the currently selected agent, if any.

        Returns:
            The selected Agent or None.
        """
        node = self.cursor_node
        if node and node.data and node.data.is_agent:
            return node.data.agent
        return None

    def get_selected_path(self) -> str | None:
        """Get the path of the currently selected node.

        Returns:
            The path string or None.
        """
        node = self.cursor_node
        if node and node.data:
            return node.data.path
        return None
