"""
Git integration service using GitPython.
Read-only by default. Write operations require explicit confirmation.
"""
import logging
from pathlib import Path
from typing import Dict, Any, List, Optional

logger = logging.getLogger(__name__)


def _get_repo(repo_path: str):
    """Get a GitPython Repo object, or raise if not a git repo."""
    try:
        import git
        return git.Repo(repo_path, search_parent_directories=True)
    except Exception as e:
        raise ValueError(f"Not a git repository or git not available: {e}")


def get_git_status(repo_path: str) -> Dict[str, Any]:
    """Return current git status: branch, staged, modified, untracked."""
    try:
        import git
        repo = _get_repo(repo_path)
        branch = repo.active_branch.name if not repo.head.is_detached else "HEAD detached"

        staged = [item.a_path for item in repo.index.diff("HEAD")]
        modified = [item.a_path for item in repo.index.diff(None)]
        untracked = repo.untracked_files

        return {
            "branch": branch,
            "staged": staged,
            "modified": modified,
            "untracked": list(untracked),
            "is_dirty": repo.is_dirty(),
        }
    except Exception as e:
        return {"error": str(e)}


def get_git_diff(repo_path: str, file_path: Optional[str] = None) -> str:
    """Get git diff for the working tree (or a specific file)."""
    try:
        repo = _get_repo(repo_path)
        if file_path:
            diff = repo.git.diff(file_path)
        else:
            diff = repo.git.diff()
        return diff or "No changes."
    except Exception as e:
        return f"Git diff failed: {e}"


def get_recent_commits(repo_path: str, n: int = 10) -> List[Dict[str, str]]:
    """Return the last N commits."""
    try:
        repo = _get_repo(repo_path)
        commits = []
        for commit in repo.iter_commits(max_count=n):
            commits.append({
                "hash": commit.hexsha[:8],
                "message": commit.message.strip(),
                "author": commit.author.name,
                "date": commit.committed_datetime.isoformat(),
            })
        return commits
    except Exception as e:
        return [{"error": str(e)}]


def get_git_log(repo_path: str, file_path: Optional[str] = None, n: int = 20) -> str:
    """Get formatted git log."""
    try:
        repo = _get_repo(repo_path)
        if file_path:
            log = repo.git.log("--oneline", f"-{n}", "--", file_path)
        else:
            log = repo.git.log("--oneline", f"-{n}")
        return log or "No commits found."
    except Exception as e:
        return f"Git log failed: {e}"
