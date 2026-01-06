"""Custom exceptions for AGM."""


class AGMError(Exception):
    """Base exception for AGM errors."""

    pass


class AgentExistsError(AGMError):
    """Raised when trying to create an agent that already exists."""

    pass


class AgentNotFoundError(AGMError):
    """Raised when an agent cannot be found."""

    pass


class GitError(AGMError):
    """Raised when a git operation fails."""

    pass


class TmuxError(AGMError):
    """Raised when a tmux operation fails."""

    pass


class ConfigError(AGMError):
    """Raised when there's a configuration error."""

    pass
