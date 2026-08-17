"""
Git tools wrapper for the agent.
"""
from typing import Optional, Dict, Any
from backend.services.git_service import get_git_status, get_git_diff, get_recent_commits


def get_status(repo_path: str) -> Dict[str, Any]:
    return get_git_status(repo_path)


def get_diff(repo_path: str, file_path: Optional[str] = None) -> str:
    return get_git_diff(repo_path, file_path)


def get_log(repo_path: str, n: int = 10) -> list:
    return get_recent_commits(repo_path, n)
