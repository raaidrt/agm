"""Confirmation dialog screen."""

from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Center, Vertical
from textual.screen import Screen
from textual.widgets import Button, Static


class ConfirmScreen(Screen[bool]):
    """A confirmation dialog screen."""

    BINDINGS = [
        Binding("escape", "cancel", "Cancel", show=False),
        Binding("y", "confirm", "Yes", show=False),
        Binding("n", "cancel", "No", show=False),
    ]

    DEFAULT_CSS = """
    ConfirmScreen {
        align: center middle;
        background: $background 80%;
    }

    #confirm-dialog {
        width: 50;
        height: auto;
        padding: 1 2;
        border: solid $warning;
        background: $surface;
    }

    #confirm-title {
        text-align: center;
        text-style: bold;
        color: $warning;
        padding-bottom: 1;
    }

    #confirm-message {
        text-align: center;
        padding: 1 0;
    }

    #button-row {
        margin-top: 1;
        height: auto;
        align: center middle;
    }

    #button-row Button {
        margin: 0 1;
    }
    """

    def __init__(self, message: str, title: str = "Confirm") -> None:
        """Initialize the confirm screen.

        Args:
            message: The confirmation message to display.
            title: The dialog title.
        """
        super().__init__()
        self.message = message
        self.title_text = title

    def compose(self) -> ComposeResult:
        """Compose the confirm dialog."""
        with Center():
            with Vertical(id="confirm-dialog"):
                yield Static(self.title_text, id="confirm-title")
                yield Static(self.message, id="confirm-message")
                with Center(id="button-row"):
                    yield Button("Yes", variant="warning", id="yes-btn")
                    yield Button("No", variant="default", id="no-btn")

    def on_mount(self) -> None:
        """Focus the No button by default."""
        self.query_one("#no-btn", Button).focus()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button presses."""
        if event.button.id == "yes-btn":
            self.dismiss(True)
        else:
            self.dismiss(False)

    def action_confirm(self) -> None:
        """Confirm the action."""
        self.dismiss(True)

    def action_cancel(self) -> None:
        """Cancel the action."""
        self.dismiss(False)
