"""Main AGM TUI Application."""

from pathlib import Path

from textual.app import App

from agm.core.agent import AgentManager
from agm.tui.screens.chooser import ChooserScreen


class AGMApp(App[str | None]):
    """Main AGM TUI Application."""

    TITLE = "AGM - Agent Manager"
    CSS_PATH = Path(__file__).parent / "styles" / "app.tcss"

    def __init__(self) -> None:
        """Initialize the AGM application."""
        super().__init__()
        self.manager = AgentManager()

    def on_mount(self) -> None:
        """Initialize the app on mount."""
        self.push_screen(ChooserScreen())

    def on_exit(self) -> None:
        """Handle app exit - attach to selected agent if any."""
        pass  # The result is handled in run()


def run_tui() -> str | None:
    """Run the TUI and return the selected agent path.

    Returns:
        The path of the selected agent, or None if no selection.
    """
    app = AGMApp()
    return app.run()
