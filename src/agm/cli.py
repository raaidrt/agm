"""Command-line interface for AGM."""

import click

from agm import __version__
from agm.core.agent import AgentManager
from agm.core.exceptions import AGMError
from agm.services.git import GitService


@click.group(invoke_without_command=True)
@click.option("--version", "-v", is_flag=True, help="Show version and exit.")
@click.pass_context
def cli(ctx: click.Context, version: bool) -> None:
    """AGM - Agent Manager for AI development workflows.

    Run without arguments to launch the interactive TUI.
    """
    if version:
        click.echo(f"agm version {__version__}")
        return

    # Verify we're in a git repository
    git = GitService()
    if not git.is_git_repo():
        raise click.ClickException("AGM must be run from within a git repository.")

    ctx.ensure_object(dict)
    ctx.obj["git"] = git

    # If no subcommand, launch the TUI
    if ctx.invoked_subcommand is None:
        from agm.tui.app import AGMApp

        app = AGMApp()
        app.run()


@cli.command()
@click.argument("path")
@click.option("--name", "-n", help="Optional display name for the agent.")
@click.option("--base", "-b", help="Base branch for the worktree.")
@click.option("--attach", "-a", is_flag=True, help="Attach to the agent after creation.")
@click.pass_context
def create(
    ctx: click.Context,
    path: str,
    name: str | None,
    base: str | None,
    attach: bool,
) -> None:
    """Create a new agent at the specified path.

    PATH is the hierarchical path for the agent (e.g., feature/auth/login).
    """
    try:
        manager = AgentManager()
        agent = manager.create_agent(path, name=name, base_branch=base)
        click.echo(f"Created agent: {agent.display_name}")
        click.echo(f"  Path: {agent.path}")
        click.echo(f"  Worktree: {agent.worktree_path}")
        click.echo(f"  Branch: {agent.worktree_branch}")
        click.echo(f"  Session: {agent.tmux_session}")

        if attach:
            click.echo("\nAttaching to session...")
            manager.attach_to_agent(agent.path)
    except AGMError as e:
        raise click.ClickException(str(e)) from e


@cli.command()
@click.argument("path")
@click.pass_context
def attach(ctx: click.Context, path: str) -> None:
    """Attach to an existing agent's tmux session.

    PATH is the agent path to attach to.
    """
    try:
        manager = AgentManager()
        manager.attach_to_agent(path)
    except AGMError as e:
        raise click.ClickException(str(e)) from e


@cli.command("list")
@click.option(
    "--status",
    "-s",
    type=click.Choice(["active", "stopped", "archived", "all"]),
    default="all",
    help="Filter by status.",
)
@click.pass_context
def list_agents(ctx: click.Context, status: str) -> None:
    """List all agents."""
    try:
        manager = AgentManager()
        manager.sync_status()  # Sync before listing
        agents = manager.list_agents(status_filter=status)

        if not agents:
            click.echo("No agents found.")
            return

        # Find max path length for formatting
        max_path = max(len(a.path) for a in agents)

        for agent in agents:
            status_char = {
                "active": click.style("●", fg="green"),
                "stopped": click.style("○", fg="yellow"),
                "archived": click.style("◌", fg="bright_black"),
            }.get(agent.status.value, "?")

            name_part = f" ({agent.name})" if agent.name else ""
            click.echo(f"{status_char} {agent.path:<{max_path}}{name_part}")
    except AGMError as e:
        raise click.ClickException(str(e)) from e


@cli.command()
@click.argument("path")
@click.option("--force", "-f", is_flag=True, help="Force removal without confirmation.")
@click.pass_context
def remove(ctx: click.Context, path: str, force: bool) -> None:
    """Remove an agent and its associated resources.

    This will delete the git worktree and kill the tmux session.
    """
    try:
        manager = AgentManager()
        agent = manager.get_agent(path)

        if not agent:
            raise click.ClickException(f"No agent found at path: {path}")

        if not force:
            click.confirm(
                f"Remove agent '{agent.display_name}' at '{agent.path}'?\n"
                f"This will delete the worktree and kill the tmux session.",
                abort=True,
            )

        manager.remove_agent(path)
        click.echo(f"Removed agent at {path}")
    except AGMError as e:
        raise click.ClickException(str(e)) from e


@cli.command()
@click.argument("path")
@click.pass_context
def info(ctx: click.Context, path: str) -> None:
    """Show detailed information about an agent."""
    try:
        manager = AgentManager()
        manager.sync_status()
        agent = manager.get_agent(path)

        if not agent:
            raise click.ClickException(f"No agent found at path: {path}")

        click.echo(f"Agent: {agent.display_name}")
        click.echo(f"  Path: {agent.path}")
        click.echo(f"  Status: {agent.status.value}")
        click.echo(f"  Worktree: {agent.worktree_path}")
        click.echo(f"  Branch: {agent.worktree_branch}")
        click.echo(f"  Session: {agent.tmux_session}")
        click.echo(f"  Created: {agent.created_at}")
        if agent.last_accessed:
            click.echo(f"  Last accessed: {agent.last_accessed}")
    except AGMError as e:
        raise click.ClickException(str(e)) from e


@cli.command()
@click.pass_context
def sync(ctx: click.Context) -> None:
    """Sync agent statuses with actual tmux sessions."""
    try:
        manager = AgentManager()
        manager.sync_status()
        click.echo("Agent statuses synchronized.")
    except AGMError as e:
        raise click.ClickException(str(e)) from e


if __name__ == "__main__":
    cli()
