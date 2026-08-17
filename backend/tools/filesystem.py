"""
Filesystem tools — safe read and list operations.
All paths are validated to stay within the project directory.
"""
import os
from pathlib import Path
from typing import Dict, Any, List
from backend.utils.security import is_safe_path

MAX_FILE_READ = 100_000  # 100KB per tool call


def read_file(base_path: str, relative_path: str) -> Dict[str, Any]:
    """Read a file's content. Restricted to base_path."""
    base = Path(base_path).resolve()
    target = (base / relative_path).resolve()

    if not is_safe_path(str(base), str(target)):
        return {"error": f"Access denied: path outside project directory"}

    if not target.exists():
        return {"error": f"File not found: {relative_path}"}

    if not target.is_file():
        return {"error": f"Not a file: {relative_path}"}

    size = target.stat().st_size
    if size > MAX_FILE_READ:
        content = target.read_text(encoding="utf-8", errors="replace")[:MAX_FILE_READ]
        return {"content": content, "truncated": True, "size": size}

    try:
        content = target.read_text(encoding="utf-8", errors="replace")
        return {"content": content, "truncated": False, "size": size}
    except Exception as e:
        return {"error": f"Could not read file: {e}"}


def list_files(base_path: str, directory: str = "") -> Dict[str, Any]:
    """List files in a directory. Restricted to base_path."""
    base = Path(base_path).resolve()
    target = (base / directory).resolve() if directory else base

    if not is_safe_path(str(base), str(target)):
        return {"error": "Access denied: path outside project directory"}

    if not target.exists():
        return {"error": f"Directory not found: {directory}"}

    items: List[Dict] = []
    try:
        for item in sorted(target.iterdir()):
            items.append({
                "name": item.name,
                "type": "directory" if item.is_dir() else "file",
                "size": item.stat().st_size if item.is_file() else None,
                "path": str(item.relative_to(base)),
            })
        return {"directory": directory or ".", "items": items}
    except Exception as e:
        return {"error": str(e)}
