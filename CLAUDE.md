# AGM Development Guide

## Project Overview

AGM (Agent Manager) is a terminal-based CLI tool for managing AI agents across git worktrees with tmux sessions. Built with Python 3.11+, using Click for CLI, Textual for TUI, SQLAlchemy for persistence, and libtmux for tmux integration.

## Quick Reference

```bash
# Install dependencies
uv sync

# Run the CLI
uv run agm --help
uv run agm list
uv run agm create test/agent

# Run with dev dependencies
uv sync --group dev

# Run tests
uv run pytest

# Run linter
uv run ruff check src/
uv run ruff format src/

# Run TUI in dev mode (with hot reload)
uv run textual run --dev src/agm/tui/app.py
```

## Project Structure

```
src/agm/
├── cli.py              # Click CLI entry point
├── core/
│   ├── agent.py        # AgentManager - main business logic
│   ├── path_tree.py    # Hierarchical path structure for TUI
│   └── exceptions.py   # Custom exception classes
├── models/
│   ├── base.py         # SQLAlchemy engine and session factory
│   └── agent.py        # Agent model (SQLAlchemy ORM)
├── services/
│   ├── git.py          # Git worktree operations
│   └── tmux.py         # Tmux session management via libtmux
├── tui/
│   ├── app.py          # Main Textual application
│   ├── screens/
│   │   ├── chooser.py  # Main agent selection screen
│   │   ├── create.py   # New agent creation form
│   │   └── confirm.py  # Confirmation dialog
│   ├── widgets/
│   │   └── agent_tree.py  # Custom Tree widget
│   └── styles/
│       └── app.tcss    # Textual CSS styles
└── config/             # (Future) Configuration management
```

## Key Patterns

### Data Flow

1. **CLI** (`cli.py`) → **AgentManager** (`core/agent.py`) → **Services** (`services/`)
2. **TUI** (`tui/app.py`) → **Screens** → **AgentManager** → **Services**

### Agent Lifecycle

1. `AgentManager.create_agent()`:
   - Creates git worktree via `GitService`
   - Creates tmux session via `TmuxService`
   - Persists to SQLite via SQLAlchemy

2. `AgentManager.attach_to_agent()`:
   - Looks up agent in DB
   - Recreates tmux session if needed
   - Calls `os.execvp()` to replace process with tmux attach

3. `AgentManager.remove_agent()`:
   - Kills tmux session
   - Removes git worktree
   - Deletes from database

### Naming Conventions

| Item | Format | Example |
|------|--------|---------|
| Agent path | `/<segment>/<segment>` | `/feature/auth` |
| Git branch | `agm-<segments-joined>` | `agm-feature-auth` |
| Tmux session | `agm_<segments_joined>` | `agm_feature_auth` |

### Storage Locations

All AGM data is stored in `.git/agm/` to keep it repo-specific:
- Database: `.git/agm/agm.db`
- Worktrees: `.git/agm/worktrees/<branch-name>/`

## Important Files

### `src/agm/core/agent.py`
The `AgentManager` class is the central orchestrator. All agent operations go through here. Key methods:
- `create_agent(path, name, base_branch)` - Full agent creation
- `attach_to_agent(path)` - Attach to tmux (replaces process)
- `remove_agent(path)` - Full cleanup
- `sync_status()` - Sync DB with actual tmux state
- `get_path_tree()` - Build tree for TUI display

### `src/agm/models/agent.py`
SQLAlchemy model with fields:
- `path` - Unique hierarchical path
- `name` - Optional display name
- `worktree_path`, `worktree_branch` - Git worktree info
- `tmux_session` - Tmux session name
- `status` - ACTIVE, STOPPED, or ARCHIVED

### `src/agm/tui/screens/chooser.py`
Main TUI screen. Key bindings defined in `BINDINGS`. Uses `AgentTree` widget for display.

## Testing

```bash
# Run all tests
uv run pytest

# Run with coverage
uv run pytest --cov=agm

# Run specific test file
uv run pytest tests/test_core/test_agent.py

# Run with verbose output
uv run pytest -v
```

### Test Fixtures

Tests should use fixtures that:
- Create temporary git repos (use `tmp_path` fixture)
- Mock tmux operations when not testing tmux integration
- Clean up worktrees and sessions after tests

## Adding Features

### Adding a New CLI Command

1. Add command in `src/agm/cli.py`:
```python
@cli.command()
@click.argument("arg")
@click.pass_context
def mycommand(ctx: click.Context, arg: str) -> None:
    """Command description."""
    manager = AgentManager()
    # ... implementation
```

### Adding a New TUI Screen

1. Create `src/agm/tui/screens/myscreen.py`:
```python
from textual.screen import Screen

class MyScreen(Screen[ReturnType]):
    BINDINGS = [...]

    def compose(self) -> ComposeResult:
        yield ...
```

2. Push screen from another screen:
```python
self.app.push_screen(MyScreen(), callback)
```

### Adding a New Service

1. Create `src/agm/services/myservice.py`
2. Export in `src/agm/services/__init__.py`
3. Inject into `AgentManager` if needed

## Common Tasks

### Debugging TUI

```bash
# Run with Textual devtools (shows CSS, DOM tree, logs)
uv run textual run --dev src/agm/tui/app.py

# In another terminal, connect console
uv run textual console
```

### Database Inspection

```bash
# SQLite CLI (database is in .git/agm/agm.db)
sqlite3 .git/agm/agm.db ".schema"
sqlite3 .git/agm/agm.db "SELECT * FROM agents;"
```

### Manual Cleanup

```bash
# Remove all AGM worktrees
git worktree list | grep agm | awk '{print $1}' | xargs -I {} git worktree remove --force {}

# Kill all AGM tmux sessions
tmux list-sessions | grep agm | cut -d: -f1 | xargs -I {} tmux kill-session -t {}

# Remove AGM database
rm -rf .git/agm/
```

## Dependencies

Key dependencies and their purposes:
- `click` - CLI framework
- `textual` - TUI framework (async, CSS-styled)
- `sqlalchemy` - ORM for SQLite persistence
- `libtmux` - Python API for tmux
- `rich` - Terminal formatting (used by Textual)

Dev dependencies:
- `pytest` - Testing framework
- `pytest-cov` - Coverage reporting
- `ruff` - Linter and formatter
- `textual-dev` - TUI development tools
