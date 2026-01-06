"""Tmux session management service."""

import os
from pathlib import Path

import libtmux

from agm.core.exceptions import TmuxError


class TmuxService:
    """Service for tmux session management."""

    def __init__(self) -> None:
        """Initialize the tmux service."""
        self._server: libtmux.Server | None = None

    @property
    def server(self) -> libtmux.Server:
        """Get or create the tmux server connection."""
        if self._server is None:
            self._server = libtmux.Server()
        return self._server

    def session_exists(self, session_name: str) -> bool:
        """Check if a tmux session exists.

        Args:
            session_name: Name of the session to check.

        Returns:
            True if session exists, False otherwise.
        """
        try:
            sessions = self.server.sessions
            return any(s.name == session_name for s in sessions)
        except Exception:
            return False

    def create_session(
        self,
        session_name: str,
        working_dir: str | Path,
        window_name: str = "main",
    ) -> libtmux.Session:
        """Create a new tmux session.

        Args:
            session_name: Name for the new session.
            working_dir: Working directory for the session.
            window_name: Name for the initial window.

        Returns:
            The created tmux session.

        Raises:
            TmuxError: If session creation fails.
        """
        working_dir = Path(working_dir)

        if not working_dir.exists():
            raise TmuxError(f"Working directory does not exist: {working_dir}")

        if self.session_exists(session_name):
            raise TmuxError(f"Session already exists: {session_name}")

        # Create session in detached mode
        session = self.server.new_session(
            session_name=session_name,
            start_directory=str(working_dir),
            window_name=window_name,
            attach=False,
        )

        return session

    def attach_session(self, session_name: str) -> None:
        """Attach to an existing tmux session.

        This replaces the current process with tmux attach.

        Args:
            session_name: Name of the session to attach to.

        Raises:
            TmuxError: If session doesn't exist.
        """
        if not self.session_exists(session_name):
            raise TmuxError(f"Session does not exist: {session_name}")

        # Check if we're already inside tmux
        if os.environ.get("TMUX"):
            # Switch to the session instead of attaching
            os.execvp("tmux", ["tmux", "switch-client", "-t", session_name])
        else:
            # Use os.execvp to replace current process
            os.execvp("tmux", ["tmux", "attach-session", "-t", session_name])

    def kill_session(self, session_name: str) -> None:
        """Kill a tmux session.

        Args:
            session_name: Name of the session to kill.
        """
        try:
            sessions = self.server.sessions
            for session in sessions:
                if session.name == session_name:
                    session.kill()
                    return
        except Exception:
            pass  # Session might already be gone

    def send_keys(
        self,
        session_name: str,
        keys: str,
        enter: bool = True,
    ) -> None:
        """Send keys to a session's active pane.

        Args:
            session_name: Name of the session.
            keys: Keys to send.
            enter: Whether to press Enter after the keys.

        Raises:
            TmuxError: If session not found.
        """
        try:
            sessions = self.server.sessions
            for session in sessions:
                if session.name == session_name:
                    pane = session.active_pane
                    if pane:
                        pane.send_keys(keys, enter=enter)
                    return
        except Exception as e:
            raise TmuxError(f"Failed to send keys: {e}") from e

        raise TmuxError(f"Session not found: {session_name}")

    def list_sessions(self) -> list[dict[str, str | int | bool]]:
        """List all AGM-related tmux sessions.

        Returns:
            List of session information dictionaries.
        """
        sessions: list[dict[str, str | int | bool]] = []
        try:
            for session in self.server.sessions:
                if session.name and session.name.startswith("agm"):
                    sessions.append(
                        {
                            "name": session.name,
                            "windows": len(session.windows),
                            "attached": bool(session.attached),
                        }
                    )
        except Exception:
            pass  # Server might not be running

        return sessions
