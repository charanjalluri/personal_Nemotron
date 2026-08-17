"""
Search tools — find content in project files.
"""
import os
import re
import fnmatch
from pathlib import Path
from typing import Dict, Any, Optional, List
from backend.utils.security import is_safe_path
from backend.services.project_analyzer import IGNORE_DIRS, IGNORE_EXTENSIONS

MAX_RESULTS = 50
MAX_LINE_LENGTH = 300


def search_files(base_path: str, query: str, file_pattern: Optional[str] = None) -> Dict[str, Any]:
    """
    Search for text content across project files.
    Returns matching files, line numbers, and snippets.
    """
    base = Path(base_path).resolve()
    results: List[Dict] = []
    total_checked = 0

    query_lower = query.lower()

    for root, dirs, filenames in os.walk(base):
        # Prune ignored dirs
        dirs[:] = [d for d in dirs if d not in IGNORE_DIRS]
        root_path = Path(root)

        for filename in filenames:
            ext = Path(filename).suffix.lower()
            if ext in IGNORE_EXTENSIONS:
                continue
            if file_pattern and not fnmatch.fnmatch(filename, file_pattern):
                continue

            file_path = root_path / filename
            if not is_safe_path(str(base), str(file_path)):
                continue

            total_checked += 1
            if len(results) >= MAX_RESULTS:
                break

            try:
                content = file_path.read_text(encoding="utf-8", errors="replace")
                matches = []
                for line_num, line in enumerate(content.splitlines(), 1):
                    if query_lower in line.lower():
                        matches.append({
                            "line": line_num,
                            "content": line[:MAX_LINE_LENGTH],
                        })
                if matches:
                    results.append({
                        "file": str(file_path.relative_to(base)),
                        "matches": matches[:10],  # Max 10 matches per file
                        "match_count": len(matches),
                    })
            except Exception:
                continue

    return {
        "query": query,
        "results": results,
        "total_matches": len(results),
        "files_checked": total_checked,
    }
