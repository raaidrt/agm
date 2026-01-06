# AGM - Agent Manager

A terminal-based CLI tool for managing AI agents across git worktrees with tmux sessions.

## Installation

```bash
uv sync
```

## Usage

Launch the interactive TUI:

```bash
agm
```

### Commands

- `agm` - Launch interactive TUI
- `agm create <path> [-n name]` - Create a new agent
- `agm attach <path>` - Attach to an agent's tmux session
- `agm list [-s status]` - List all agents
- `agm remove <path> [-f]` - Remove an agent
- `agm info <path>` - Show agent details
- `agm sync` - Sync agent statuses with tmux

### TUI Keybindings

- `j/k` - Navigate up/down (vim-style)
- `Tab` - Expand/collapse folder
- `Enter` - Select and attach to agent
- `i` - Create new agent
- `d` - Delete agent
- `r` - Refresh
- `q` - Quit

## Requirements

- Python 3.11+
- Git (for worktrees)
- tmux (for session management)
