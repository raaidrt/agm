"""Main agent chooser screen with tree navigation."""

from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Container, Vertical
from textual.screen import Screen
from textual.widgets import Footer, Header, Static

from agm.core.agent import AgentManager
from agm.tui.widgets.agent_tree import AgentTree


class StatusBar(Static):
    """Status bar showing current selection and stats."""

    DEFAULT_CSS = """
    StatusBar {
        dock: bottom;
        height: 1;
        background: $surface;
        padding: 0 1;
        color: $text-muted;
    }
    """

    def update_status(self, message: str, total: int = 0, active: int = 0) -> None:
        """Update the status bar content.

        Args:
            message: Status message to display.
            total: Total number of agents.
            active: Number of active agents.
        """
        stats = f"Agents: {total} | Active: {active}" if total > 0 else "No agents"
        self.update(f"{message} | {stats}" if message else stats)


class EmptyState(Static):
    """Displayed when there are no agents."""

    DEFAULT_CSS = """
    EmptyState {
        width: 100%;
        height: 100%;
        content-align: center middle;
        text-align: center;
        color: $text-muted;
    }
    """

    def compose(self) -> ComposeResult:
        yield Static(
            "No agents yet.\n\n"
            "Press [bold]i[/bold] to create a new agent,\n"
            "or use [bold]agm create <path>[/bold] from the command line."
        )


class ChooserScreen(Screen[None]):
    """Main agent chooser screen with tree navigation."""

    BINDINGS = [
        # Vim-like navigation
        Binding("j", "cursor_down", "Down", show=False),
        Binding("k", "cursor_up", "Up", show=False),
        Binding("g", "cursor_top", "Top", show=False),
        Binding("G", "cursor_bottom", "Bottom", show=False),
        Binding("tab", "toggle_expand", "Expand/Collapse", show=True),
        Binding("enter", "select_agent", "Select", show=True),
        Binding("i", "create_agent", "New", show=True),
        Binding("d", "delete_agent", "Delete", show=False),
        Binding("r", "refresh", "Refresh", show=True),
        Binding("q", "quit", "Quit", show=True),
    ]

    def __init__(self) -> None:
        """Initialize the chooser screen."""
        super().__init__()
        self.manager = AgentManager()

    def compose(self) -> ComposeResult:
        """Compose the chooser screen layout."""
        yield Header()
        with Container(id="main-container"):
            with Vertical(id="tree-container"):
                yield AgentTree(id="agent-tree")
            yield EmptyState(id="empty-state")
        yield StatusBar(id="status-bar")
        yield Footer()

    def on_mount(self) -> None:
        """Load agents on mount."""
        self.refresh_tree()
        # Focus the tree
        tree = self.query_one("#agent-tree", AgentTree)
        tree.focus()

    def refresh_tree(self) -> None:
        """Refresh the agent tree from database."""
        self.manager.sync_status()
        path_tree = self.manager.get_path_tree()

        tree = self.query_one("#agent-tree", AgentTree)
        tree.load_from_path_tree(path_tree)

        # Update visibility of tree vs empty state
        tree_container = self.query_one("#tree-container")
        empty_state = self.query_one("#empty-state")

        agent_count = path_tree.count_agents()
        if agent_count > 0:
            tree_container.display = True
            empty_state.display = False
        else:
            tree_container.display = False
            empty_state.display = True

        # Update status bar
        agents = self.manager.list_agents()
        active_count = sum(1 for a in agents if a.status.value == "active")
        status_bar = self.query_one("#status-bar", StatusBar)
        status_bar.update_status("", len(agents), active_count)

    def action_cursor_down(self) -> None:
        """Move cursor down (vim j)."""
        tree = self.query_one("#agent-tree", AgentTree)
        tree.action_cursor_down()

    def action_cursor_up(self) -> None:
        """Move cursor up (vim k)."""
        tree = self.query_one("#agent-tree", AgentTree)
        tree.action_cursor_up()

    def action_cursor_top(self) -> None:
        """Move cursor to top (vim g)."""
        tree = self.query_one("#agent-tree", AgentTree)
        tree.action_scroll_home()

    def action_cursor_bottom(self) -> None:
        """Move cursor to bottom (vim G)."""
        tree = self.query_one("#agent-tree", AgentTree)
        tree.action_scroll_end()

    def action_toggle_expand(self) -> None:
        """Toggle expansion of current node."""
        tree = self.query_one("#agent-tree", AgentTree)
        node = tree.cursor_node
        if node and node.allow_expand:
            node.toggle()

    def action_select_agent(self) -> None:
        """Select and attach to the current agent."""
        tree = self.query_one("#agent-tree", AgentTree)
        agent = tree.get_selected_agent()

        if agent:
            # Exit the app and attach to the session
            self.app.exit(result=agent.path)

    def action_create_agent(self) -> None:
        """Switch to create agent screen."""
        from agm.tui.screens.create import CreateScreen

        self.app.push_screen(CreateScreen(), self._on_create_complete)

    def _on_create_complete(self, result: str | None) -> None:
        """Handle completion of create screen.

        Args:
            result: The created agent path, or None if cancelled.
        """
        if result:
            # Refresh and optionally attach
            self.refresh_tree()
            # Auto-attach to the new agent
            self.app.exit(result=result)
        else:
            self.refresh_tree()

    def action_delete_agent(self) -> None:
        """Delete the selected agent."""
        tree = self.query_one("#agent-tree", AgentTree)
        agent = tree.get_selected_agent()

        if agent:
            from agm.tui.screens.confirm import ConfirmScreen

            self.app.push_screen(
                ConfirmScreen(
                    f"Delete agent '{agent.display_name}'?\n\n"
                    f"This will remove the worktree and kill the tmux session."
                ),
                lambda confirmed: self._on_delete_confirmed(confirmed, agent.path),
            )

    def _on_delete_confirmed(self, confirmed: bool, path: str) -> None:
        """Handle delete confirmation.

        Args:
            confirmed: Whether the user confirmed.
            path: The agent path to delete.
        """
        if confirmed:
            self.manager.remove_agent(path)
            self.refresh_tree()

    def action_refresh(self) -> None:
        """Refresh the agent list."""
        self.refresh_tree()
        status_bar = self.query_one("#status-bar", StatusBar)
        status_bar.update_status("Refreshed", 0, 0)
        self.refresh_tree()  # This will update counts properly

    def action_quit(self) -> None:
        """Quit the application."""
        self.app.exit()
