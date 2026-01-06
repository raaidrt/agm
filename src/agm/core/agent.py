"""Agent lifecycle management."""

from datetime import datetime
from pathlib import Path

from agm.core.exceptions import AgentExistsError, AgentNotFoundError
from agm.core.path_tree import PathTree
from agm.models.agent import Agent, AgentStatus
from agm.models.base import create_session_factory
from agm.services.git import GitService
from agm.services.tmux import TmuxService


class AgentManager:
    """Manages the lifecycle of AI agents."""

    def __init__(self, repo_path: Path | None = None) -> None:
        """Initialize the agent manager.

        Args:
            repo_path: Path to the git repository. Defaults to current directory.
        """
        self.repo_path = repo_path or Path.cwd()
        self.Session = create_session_factory()
        self.git = GitService(self.repo_path)
        self.tmux = TmuxService()

    def create_agent(
        self,
        path: str,
        name: str | None = None,
        base_branch: str | None = None,
    ) -> Agent:
        """Create a new agent with worktree and tmux session.

        Args:
            path: The agent path (e.g., "feature/auth/login").
            name: Optional display name for the agent.
            base_branch: Branch to base the worktree on. Defaults to main/master.

        Returns:
            The created Agent instance.

        Raises:
            AgentExistsError: If an agent already exists at the path.
            GitError: If worktree creation fails.
            TmuxError: If session creation fails.
        """
        path = self._normalize_path(path)

        with self.Session() as session:
            # Check for existing agent
            existing = session.query(Agent).filter(Agent.path == path).first()
            if existing:
                raise AgentExistsError(f"Agent already exists at path: {path}")

            # Generate unique identifiers
            branch_name = self._path_to_branch(path)
            session_name = self._path_to_session(path)

            # Create git worktree
            worktree_path = self.git.create_worktree(
                branch_name=branch_name,
                base_branch=base_branch,
            )

            # Create tmux session
            self.tmux.create_session(
                session_name=session_name,
                working_dir=worktree_path,
            )

            # Persist agent
            agent = Agent(
                path=path,
                name=name,
                worktree_path=str(worktree_path),
                worktree_branch=branch_name,
                tmux_session=session_name,
            )
            session.add(agent)
            session.commit()
            session.refresh(agent)

            return agent

    def attach_to_agent(self, path: str) -> None:
        """Attach to an agent's tmux session.

        This will replace the current process with tmux attach.

        Args:
            path: The agent path to attach to.

        Raises:
            AgentNotFoundError: If no agent exists at the path.
        """
        path = self._normalize_path(path)

        with self.Session() as session:
            agent = session.query(Agent).filter(Agent.path == path).first()
            if not agent:
                raise AgentNotFoundError(f"No agent found at path: {path}")

            # Ensure tmux session exists, recreate if needed
            if not self.tmux.session_exists(agent.tmux_session):
                self.tmux.create_session(
                    session_name=agent.tmux_session,
                    working_dir=agent.worktree_path,
                )
                agent.status = AgentStatus.ACTIVE

            # Update last accessed
            agent.last_accessed = datetime.utcnow()
            session.commit()

            # Attach (this will replace the current process)
            self.tmux.attach_session(agent.tmux_session)

    def get_agent(self, path: str) -> Agent | None:
        """Get an agent by path.

        Args:
            path: The agent path.

        Returns:
            The Agent if found, None otherwise.
        """
        path = self._normalize_path(path)

        with self.Session() as session:
            return session.query(Agent).filter(Agent.path == path).first()

    def get_path_tree(self) -> PathTree[Agent]:
        """Build a tree structure from all agent paths.

        Returns:
            A PathTree containing all agents.
        """
        with self.Session() as session:
            agents = session.query(Agent).all()
            tree: PathTree[Agent] = PathTree()
            for agent in agents:
                tree.add_path(agent.path, agent)
            return tree

    def list_agents(self, status_filter: str = "all") -> list[Agent]:
        """List agents with optional status filter.

        Args:
            status_filter: Filter by status ("active", "stopped", "archived", "all").

        Returns:
            List of Agent instances matching the filter.
        """
        with self.Session() as session:
            query = session.query(Agent)
            if status_filter != "all":
                status = AgentStatus(status_filter)
                query = query.filter(Agent.status == status)
            return list(query.order_by(Agent.path).all())

    def remove_agent(self, path: str) -> None:
        """Remove an agent and clean up resources.

        Args:
            path: The agent path to remove.

        Raises:
            AgentNotFoundError: If no agent exists at the path.
        """
        path = self._normalize_path(path)

        with self.Session() as session:
            agent = session.query(Agent).filter(Agent.path == path).first()
            if not agent:
                raise AgentNotFoundError(f"No agent found at path: {path}")

            # Kill tmux session if running
            if self.tmux.session_exists(agent.tmux_session):
                self.tmux.kill_session(agent.tmux_session)

            # Remove worktree
            self.git.remove_worktree(agent.worktree_path)

            # Delete from database
            session.delete(agent)
            session.commit()

    def sync_status(self) -> None:
        """Sync agent statuses with actual tmux session states."""
        with self.Session() as session:
            agents = session.query(Agent).all()
            for agent in agents:
                session_exists = self.tmux.session_exists(agent.tmux_session)
                if session_exists and agent.status != AgentStatus.ACTIVE:
                    agent.status = AgentStatus.ACTIVE
                elif not session_exists and agent.status == AgentStatus.ACTIVE:
                    agent.status = AgentStatus.STOPPED
            session.commit()

    def _normalize_path(self, path: str) -> str:
        """Normalize agent path format.

        Args:
            path: The input path.

        Returns:
            Normalized path starting with /.
        """
        return "/" + path.strip("/").lower()

    def _path_to_branch(self, path: str) -> str:
        """Convert agent path to git branch name.

        Args:
            path: The agent path.

        Returns:
            A valid git branch name.
        """
        # e.g., /feature/auth/login -> agm-feature-auth-login
        return "agm" + path.replace("/", "-")

    def _path_to_session(self, path: str) -> str:
        """Convert agent path to tmux session name.

        Args:
            path: The agent path.

        Returns:
            A valid tmux session name.
        """
        # e.g., /feature/auth/login -> agm_feature_auth_login
        return "agm" + path.replace("/", "_")
