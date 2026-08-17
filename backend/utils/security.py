"""
Security utilities — path traversal protection, file validation.
"""
from __future__ import annotations
import os
import re
from typing import Tuple, Set
from pathlib import Path

ALLOWED_UPLOAD_EXTENSIONS: Set[str] = {
    ".pdf", ".txt", ".md", ".docx", ".csv", ".json",
}

ALLOWED_PROJECT_EXTENSIONS: Set[str] = {
    ".zip", ".py", ".js", ".ts", ".jsx", ".tsx", ".java", ".cpp",
    ".c", ".cs", ".go", ".rs", ".rb", ".php", ".html", ".css",
    ".scss", ".sql", ".json", ".yaml", ".yml", ".md", ".sh",
    ".ps1", ".toml", ".xml", ".txt",
}


def is_safe_path(base: str, target: str) -> bool:
    """
    Check that target path does not escape base directory.
    Prevents path traversal attacks.
    """
    try:
        base_resolved = Path(base).resolve()
        target_resolved = Path(target).resolve()
        return str(target_resolved).startswith(str(base_resolved))
    except Exception:
        return False


def validate_upload_file(filename: str, file_size: int, max_size: int) -> Tuple[bool, str]:
    """
    Validate a document upload.
    Returns (is_valid, error_message).
    """
    if file_size > max_size:
        max_mb = max_size / (1024 * 1024)
        return False, f"File too large. Maximum size is {max_mb:.0f}MB."

    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_UPLOAD_EXTENSIONS:
        allowed = ", ".join(sorted(ALLOWED_UPLOAD_EXTENSIONS))
        return False, f"File type '{ext}' not supported. Allowed: {allowed}"

    return True, ""


def validate_project_file(filename: str, file_size: int, max_size: int) -> Tuple[bool, str]:
    """Validate a project upload."""
    if file_size > max_size:
        max_mb = max_size / (1024 * 1024)
        return False, f"Project too large. Maximum size is {max_mb:.0f}MB."

    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_PROJECT_EXTENSIONS:
        return False, f"File type '{ext}' not supported for project upload."

    return True, ""


def sanitize_filename(filename: str) -> str:
    """Remove dangerous characters from filenames."""
    # Keep only alphanumeric, dots, dashes, underscores
    name = Path(filename).stem
    ext = Path(filename).suffix
    safe_name = re.sub(r"[^\w\-.]", "_", name)
    safe_ext = re.sub(r"[^\w.]", "", ext)
    return safe_name + safe_ext


def sanitize_input(text: str, max_length: int = 32000) -> str:
    """Basic input sanitization — trim length, strip null bytes."""
    if not text:
        return ""
    text = text.replace("\x00", "")  # Remove null bytes
    return text[:max_length]
