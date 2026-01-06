"""Git worktree management service."""

import subprocess
from pathlib import Path

from agm.core.exceptions import GitError


class GitService:
    """Service for git operations, specifically worktree management."""

    def __init__(self, repo_path: Path | None = None):
        """Initialize the git service.

        Args:
            repo_path: Path to the git repository. Defaults to current directory.
        """
        self.repo_path = repo_path or Path.cwd()
        self._worktrees_dir = self.repo_path / ".git" / "agm" / "worktrees"

    def is_git_repo(self) -> bool:
        """Check if current directory is a git repository."""
        try:
            self._run_git(["rev-parse", "--git-dir"])
            return True
        except GitError:
            return False

    def get_current_branch(self) -> str:
        """Get the current branch name."""
        result = self._run_git(["rev-parse", "--abbrev-ref", "HEAD"])
        return result.strip()

    def get_default_branch(self) -> str:
        """Get the default branch name (main or master)."""
        # Try to get from remote
        try:
            result = self._run_git(
                ["symbolic-ref", "refs/remotes/origin/HEAD", "--short"]
            )
            return result.strip().replace("origin/", "")
        except GitError:
            pass

        # Fall back to checking if main or master exists
        for branch in ["main", "master"]:
            if self.branch_exists(branch):
                return branch

        # Last resort: current branch
        return self.get_current_branch()

    def branch_exists(self, branch_name: str) -> bool:
        """Check if a branch exists."""
        try:
            self._run_git(["rev-parse", "--verify", f"refs/heads/{branch_name}"])
            return True
        except GitError:
            return False

    def create_worktree(
        self,
        branch_name: str,
        base_branch: str | None = None,
    ) -> Path:
        """Create a new worktree with a new branch.

        Args:
            branch_name: Name for the new branch.
            base_branch: Branch to base the new worktree on. Defaults to main/master.

        Returns:
            Path to the created worktree directory.

        Raises:
            GitError: If worktree creation fails.
        """
        if base_branch is None:
            base_branch = self.get_default_branch()

        self._worktrees_dir.mkdir(parents=True, exist_ok=True)

        # Sanitize branch name for directory
        dir_name = branch_name.replace("/", "-")
        worktree_dir = self._worktrees_dir / dir_name

        if worktree_dir.exists():
            raise GitError(f"Worktree directory already exists: {worktree_dir}")

        # Create new branch and worktree
        try:
            self._run_git(
                [
                    "worktree",
                    "add",
                    "-b",
                    branch_name,
                    str(worktree_dir),
                    base_branch,
                ]
            )
        except GitError as e:
            # If branch exists, try without -b
            if "already exists" in str(e):
                self._run_git(
                    [
                        "worktree",
                        "add",
                        str(worktree_dir),
                        branch_name,
                    ]
                )
            else:
                raise

        return worktree_dir

    def remove_worktree(self, worktree_path: str | Path) -> None:
        """Remove a worktree.

        Args:
            worktree_path: Path to the worktree to remove.
        """
        worktree_path = Path(worktree_path)

        if worktree_path.exists():
            self._run_git(["worktree", "remove", "--force", str(worktree_path)])

        # Prune any stale worktrees
        self._run_git(["worktree", "prune"])

    def list_worktrees(self) -> list[dict[str, str]]:
        """List all worktrees.

        Returns:
            List of dictionaries with worktree information.
        """
        result = self._run_git(["worktree", "list", "--porcelain"])
        worktrees: list[dict[str, str]] = []
        current: dict[str, str] = {}

        for line in result.strip().split("\n"):
            if not line:
                if current:
                    worktrees.append(current)
                    current = {}
            elif line.startswith("worktree "):
                current["path"] = line[9:]
            elif line.startswith("HEAD "):
                current["head"] = line[5:]
            elif line.startswith("branch "):
                current["branch"] = line[7:]
            elif line == "bare":
                current["bare"] = "true"

        if current:
            worktrees.append(current)

        return worktrees

    def _run_git(self, args: list[str]) -> str:
        """Run a git command and return output.

        Args:
            args: Arguments to pass to git.

        Returns:
            Standard output from the command.

        Raises:
            GitError: If the command fails.
        """
        try:
            result = subprocess.run(
                ["git", *args],
                cwd=self.repo_path,
                capture_output=True,
                text=True,
                check=True,
            )
            return result.stdout
        except subprocess.CalledProcessError as e:
            raise GitError(f"Git command failed: {e.stderr}") from e
