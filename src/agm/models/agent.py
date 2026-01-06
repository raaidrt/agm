"""Agent model for storing AI agent information."""

from datetime import datetime
from enum import Enum
from typing import Optional

from sqlalchemy import DateTime, Enum as SQLEnum, String, func
from sqlalchemy.orm import Mapped, mapped_column

from agm.models.base import Base


class AgentStatus(Enum):
    """Status of an agent."""

    ACTIVE = "active"  # Tmux session running
    STOPPED = "stopped"  # Tmux session stopped, worktree exists
    ARCHIVED = "archived"  # Marked for cleanup


class Agent(Base):
    """Represents an AI agent with its associated resources."""

    __tablename__ = "agents"

    # Primary identifier
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)

    # Agent identity
    path: Mapped[str] = mapped_column(String(500), unique=True, index=True)
    name: Mapped[Optional[str]] = mapped_column(String(200), default=None)

    # Resource references
    worktree_path: Mapped[str] = mapped_column(String(500))
    worktree_branch: Mapped[str] = mapped_column(String(200))
    tmux_session: Mapped[str] = mapped_column(String(200), unique=True)

    # Status tracking
    status: Mapped[AgentStatus] = mapped_column(
        SQLEnum(AgentStatus), default=AgentStatus.ACTIVE
    )

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), default=None
    )
    last_accessed: Mapped[Optional[datetime]] = mapped_column(DateTime, default=None)

    @property
    def path_parts(self) -> list[str]:
        """Split the path into individual components."""
        return self.path.strip("/").split("/") if self.path else []

    @property
    def display_name(self) -> str:
        """Return name if set, otherwise last path component."""
        if self.name:
            return self.name
        parts = self.path_parts
        return parts[-1] if parts else "unnamed"

    def __repr__(self) -> str:
        return f"<Agent(path={self.path!r}, status={self.status.value})>"
