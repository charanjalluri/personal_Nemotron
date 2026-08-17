"""
Git API — read-only git operations for the UI.
"""
import logging
from typing import Optional
from fastapi import APIRouter, HTTPException
from backend.services.git_service import get_git_status, get_git_diff, get_recent_commits, get_git_log

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/git", tags=["git"])


@router.get("/status")
def git_status(repo_path: str = "."):
    """Get current git status for a repository."""
    try:
        return get_git_status(repo_path)
    except Exception as e:
        raise HTTPException(400, str(e))


@router.get("/diff")
def git_diff(repo_path: str = ".", file_path: Optional[str] = None):
    """Get git diff."""
    diff = get_git_diff(repo_path, file_path)
    return {"diff": diff}


@router.get("/log")
def git_log(repo_path: str = ".", n: int = 20):
    """Get recent commits."""
    commits = get_recent_commits(repo_path, n)
    return {"commits": commits}
