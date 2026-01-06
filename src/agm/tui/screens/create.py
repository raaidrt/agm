"""Screen for creating a new agent."""

from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Center, Vertical
from textual.screen import Screen
from textual.widgets import Button, Footer, Header, Input, Label, Static

from agm.core.agent import AgentManager
from agm.core.exceptions import AGMError


class CreateScreen(Screen[str | None]):
    """Screen for creating a new agent."""

    BINDINGS = [
        Binding("escape", "cancel", "Cancel", show=True),
    ]

    DEFAULT_CSS = """
    CreateScreen {
        align: center middle;
    }

    #create-form {
        width: 60;
        height: auto;
        padding: 1 2;
        border: solid $primary;
        background: $surface;
    }

    #form-title {
        text-align: center;
        text-style: bold;
        padding-bottom: 1;
        border-bottom: solid $primary;
        margin-bottom: 1;
    }

    .form-label {
        margin-top: 1;
        color: $text;
    }

    #create-form Input {
        margin-top: 0;
        margin-bottom: 0;
    }

    #error-message {
        color: $error;
        margin-top: 1;
        text-align: center;
        height: auto;
    }

    #button-row {
        margin-top: 2;
        height: auto;
        align: center middle;
    }

    #button-row Button {
        margin: 0 1;
    }
    """

    def __init__(self) -> None:
        """Initialize the create screen."""
        super().__init__()
        self.manager = AgentManager()

    def compose(self) -> ComposeResult:
        """Compose the create screen layout."""
        yield Header()
        with Center():
            with Vertical(id="create-form"):
                yield Static("Create New Agent", id="form-title")
                yield Label("Path (e.g., feature/auth/login):", classes="form-label")
                yield Input(placeholder="agent/path", id="path-input")
                yield Label("Name (optional):", classes="form-label")
                yield Input(placeholder="Display name", id="name-input")
                yield Label("Base branch (optional):", classes="form-label")
                yield Input(placeholder="main", id="base-input")
                yield Static("", id="error-message")
                with Center(id="button-row"):
                    yield Button("Create", variant="primary", id="create-btn")
                    yield Button("Cancel", variant="default", id="cancel-btn")
        yield Footer()

    def on_mount(self) -> None:
        """Focus the path input on mount."""
        self.query_one("#path-input", Input).focus()

    def action_cancel(self) -> None:
        """Cancel and return to chooser."""
        self.dismiss(None)

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button presses."""
        if event.button.id == "create-btn":
            self._submit()
        elif event.button.id == "cancel-btn":
            self.dismiss(None)

    def _submit(self) -> None:
        """Submit the form to create agent."""
        path_input = self.query_one("#path-input", Input)
        name_input = self.query_one("#name-input", Input)
        base_input = self.query_one("#base-input", Input)
        error_display = self.query_one("#error-message", Static)

        path = path_input.value.strip()
        name = name_input.value.strip() or None
        base = base_input.value.strip() or None

        if not path:
            error_display.update("Error: Path is required")
            path_input.focus()
            return

        # Validate path format
        if path.startswith("/"):
            path = path[1:]

        if not all(part.isidentifier() or part.replace("-", "").isalnum()
                   for part in path.split("/")):
            error_display.update(
                "Error: Path segments must be alphanumeric (hyphens allowed)"
            )
            path_input.focus()
            return

        try:
            agent = self.manager.create_agent(path, name=name, base_branch=base)
            self.dismiss(agent.path)
        except AGMError as e:
            error_display.update(f"Error: {e}")

    def on_input_submitted(self, event: Input.Submitted) -> None:
        """Handle Enter key in inputs."""
        if event.input.id == "path-input":
            self.query_one("#name-input", Input).focus()
        elif event.input.id == "name-input":
            self.query_one("#base-input", Input).focus()
        elif event.input.id == "base-input":
            self._submit()
