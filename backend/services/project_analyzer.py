"""
Project / code analyzer service.
Extracts ZIP files or individual code files, builds a project tree,
identifies languages, and prepares context for Nemotron.
"""
import os
import re
import uuid
import zipfile
import logging
import mimetypes
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple
from sqlalchemy.orm import Session
from backend.database.models import Project, ProjectFile
from backend.utils.security import is_safe_path, sanitize_filename

logger = logging.getLogger(__name__)

PROJECTS_DIR = Path("projects")
PROJECTS_DIR.mkdir(exist_ok=True)

# Files/dirs to ignore when analyzing projects
IGNORE_DIRS = {
    "node_modules", ".git", "__pycache__", ".venv", "venv", "env",
    "dist", "build", ".next", ".nuxt", "out", "target", ".cache",
    "coverage", ".pytest_cache", ".mypy_cache", "eggs", ".eggs",
    "__snapshots__", ".parcel-cache",
}

IGNORE_EXTENSIONS = {
    ".pyc", ".pyo", ".class", ".o", ".obj", ".exe", ".dll", ".so",
    ".dylib", ".bin", ".dat", ".db", ".sqlite", ".jpg", ".jpeg",
    ".png", ".gif", ".ico", ".svg", ".woff", ".woff2", ".ttf",
    ".eot", ".mp3", ".mp4", ".wav", ".pdf", ".zip", ".tar", ".gz",
    ".lock",
}

LANGUAGE_MAP = {
    ".py": "Python", ".js": "JavaScript", ".ts": "TypeScript",
    ".jsx": "JavaScript/React", ".tsx": "TypeScript/React",
    ".java": "Java", ".cpp": "C++", ".c": "C", ".cs": "C#",
    ".go": "Go", ".rs": "Rust", ".rb": "Ruby", ".php": "PHP",
    ".swift": "Swift", ".kt": "Kotlin", ".html": "HTML",
    ".css": "CSS", ".scss": "SCSS", ".sass": "Sass",
    ".sql": "SQL", ".json": "JSON", ".yaml": "YAML", ".yml": "YAML",
    ".md": "Markdown", ".sh": "Shell", ".ps1": "PowerShell",
    ".dockerfile": "Docker", ".toml": "TOML", ".xml": "XML",
}

MAX_FILE_SIZE = 500_000  # 500KB per file for context


def extract_project(file_path: str, project_name: str, db: Session, project_id: Optional[str] = None) -> Optional[Project]:
    """Extract a ZIP project, scan files, store metadata."""
    if not project_id:
        project_id = str(uuid.uuid4())
    extract_dir = PROJECTS_DIR / project_id
    extract_dir.mkdir(parents=True, exist_ok=True)

    project = Project(
        id=project_id,
        name=project_name,
        original_filename=Path(file_path).name,
        extract_path=str(extract_dir),
        status="processing",
    )
    db.add(project)
    db.commit()

    try:
        path = Path(file_path)
        ext = path.suffix.lower()

        if ext == ".zip":
            _extract_zip(file_path, extract_dir)
        else:
            # Single file — copy it
            import shutil
            shutil.copy2(file_path, extract_dir / path.name)

        # Scan extracted files
        files = _scan_directory(extract_dir, db, project_id)
        languages = list({f.language for f in files if f.language})
        total_size = sum(f.size_bytes for f in files)

        project.file_count = len(files)
        project.total_size = total_size
        project.languages = languages
        project.status = "ready"
        db.commit()

        return project

    except Exception as e:
        logger.error(f"Project extraction failed: {e}")
        project.status = "error"
        db.commit()
        return None


def _extract_zip(zip_path: str, extract_dir: Path):
    """Safely extract ZIP with path traversal protection, size and file limits."""
    MAX_FILES = 2000
    MAX_TOTAL_EXTRACTED_SIZE = 200 * 1024 * 1024  # 200 MB
    MAX_SINGLE_FILE_SIZE = 20 * 1024 * 1024      # 20 MB

    total_extracted_size = 0
    file_count = 0

    with zipfile.ZipFile(zip_path, "r") as zf:
        namelist = zf.namelist()
        if len(namelist) > MAX_FILES:
            raise ValueError(f"Too many files in ZIP. Maximum is {MAX_FILES}.")

        total_uncompressed_size = sum(zinfo.file_size for zinfo in zf.infolist())
        if total_uncompressed_size > MAX_TOTAL_EXTRACTED_SIZE:
            raise ValueError(f"Extracted size too large. Maximum is {MAX_TOTAL_EXTRACTED_SIZE // (1024*1024)}MB.")

        for zinfo in zf.infolist():
            member = zinfo.filename
            
            # Security: check absolute path / relative path traversal
            if member.startswith("/") or ".." in member:
                logger.warning(f"Skipping unsafe ZIP entry (traversal/absolute): {member}")
                continue

            # Ignore unnecessary directories/files
            parts = Path(member).parts
            if any(part in IGNORE_DIRS for part in parts):
                continue

            member_path = extract_dir / member
            if not is_safe_path(str(extract_dir), str(member_path)):
                logger.warning(f"Skipping unsafe ZIP entry: {member}")
                continue

            if member.endswith("/"):
                member_path.mkdir(parents=True, exist_ok=True)
            else:
                if zinfo.file_size > MAX_SINGLE_FILE_SIZE:
                    logger.warning(f"Skipping file {member} because it exceeds the size limit.")
                    continue

                member_path.parent.mkdir(parents=True, exist_ok=True)
                with zf.open(member) as src, open(member_path, "wb") as dst:
                    bytes_written = 0
                    while True:
                        chunk = src.read(8192)
                        if not chunk:
                            break
                        bytes_written += len(chunk)
                        if bytes_written > MAX_SINGLE_FILE_SIZE:
                            raise ValueError(f"File {member} exceeded maximum size during extraction.")
                        dst.write(chunk)
                    
                    total_extracted_size += bytes_written
                    file_count += 1

                if total_extracted_size > MAX_TOTAL_EXTRACTED_SIZE:
                    raise ValueError("Total extracted size exceeded limit during extraction.")


def _scan_directory(base_dir: Path, db: Session, project_id: str) -> List[ProjectFile]:
    """Walk directory, register code files in DB."""
    files = []
    for root, dirs, filenames in os.walk(base_dir):
        # Prune ignored directories
        dirs[:] = [d for d in dirs if d not in IGNORE_DIRS]
        root_path = Path(root)

        for filename in filenames:
            file_path = root_path / filename
            relative = file_path.relative_to(base_dir)
            ext = file_path.suffix.lower()

            if ext in IGNORE_EXTENSIONS:
                continue

            try:
                size = file_path.stat().st_size
                language = LANGUAGE_MAP.get(ext)
                line_count = 0
                if size < MAX_FILE_SIZE and language:
                    try:
                        content = file_path.read_text(encoding="utf-8", errors="replace")
                        line_count = content.count("\n") + 1
                    except Exception:
                        pass

                pf = ProjectFile(
                    id=str(uuid.uuid4()),
                    project_id=project_id,
                    relative_path=str(relative),
                    filename=filename,
                    extension=ext,
                    size_bytes=size,
                    language=language,
                    line_count=line_count,
                )
                db.add(pf)
                files.append(pf)
            except Exception as e:
                logger.debug(f"Skipping {filename}: {e}")

    db.commit()
    return files


def get_project_tree(db: Session, project_id: str) -> Dict[str, Any]:
    """Return a nested file tree structure."""
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        return {}

    files = db.query(ProjectFile).filter(ProjectFile.project_id == project_id).all()
    tree: Dict[str, Any] = {}

    for f in files:
        parts = Path(f.relative_path).parts
        node = tree
        for part in parts[:-1]:
            node = node.setdefault(part, {})
        node[parts[-1]] = {
            "type": "file",
            "size": f.size_bytes,
            "language": f.language,
            "lines": f.line_count,
            "path": f.relative_path,
        }

    return {"name": project.name, "tree": tree, "project": {
        "id": project.id,
        "name": project.name,
        "file_count": project.file_count,
        "total_size": project.total_size,
        "languages": project.languages,
        "status": project.status,
    }}


def read_project_file(project: Project, relative_path: str) -> str:
    """Safely read a file from the project directory."""
    base = Path(project.extract_path)
    target = base / relative_path
    if not is_safe_path(str(base), str(target)):
        raise PermissionError(f"Path traversal attempt: {relative_path}")
    if not target.exists():
        raise FileNotFoundError(f"File not found: {relative_path}")
    if target.stat().st_size > MAX_FILE_SIZE:
        content = target.read_text(encoding="utf-8", errors="replace")
        return content[:MAX_FILE_SIZE] + "\n... (file truncated at 500KB)"
    return target.read_text(encoding="utf-8", errors="replace")


def is_sensitive_file(filename: str, relative_path: str) -> bool:
    """Check if the file is likely sensitive/credential-carrying."""
    name_lower = filename.lower()
    path_lower = relative_path.lower()
    
    ext = Path(filename).suffix.lower()
    sensitive_exts = {".pem", ".key", ".cer", ".pfx", ".p12", ".der", ".pkcs"}
    if ext in sensitive_exts:
        return True
        
    if name_lower.startswith(".env") or name_lower == "passwd":
        return True
        
    sensitive_patterns = ["secret", "password", "credential", "private_key", "id_rsa", "id_dsa", "id_ecdsa", "id_ed25519"]
    if any(p in name_lower for p in sensitive_patterns) or any(p in path_lower for p in sensitive_patterns):
        return True
        
    return False


def build_project_context(db: Session, project: Project, query: str, max_chars: int = 12000, active_file_path: Optional[str] = None) -> Tuple[str, List[str]]:
    """
    Intelligently select relevant files for a query.
    Returns (context_string, list_of_files_used).
    """
    files = db.query(ProjectFile).filter(ProjectFile.project_id == project.id).all()

    if not files:
        return "No files found in project.", []

    # Score files by relevance to query
    query_lower = query.lower()
    query_words = set(re.findall(r'\w+', query_lower))

    def relevance_score(f: ProjectFile) -> float:
        # Prioritize the active file heavily if specified
        if active_file_path and f.relative_path == active_file_path:
            return 1000.0

        score = 0.0
        fname_lower = f.filename.lower()
        path_lower = f.relative_path.lower()

        # Exact filename match
        if any(w in fname_lower for w in query_words):
            score += 3.0
        # Path match
        if any(w in path_lower for w in query_words):
            score += 1.5
        # Prefer code files
        if f.language:
            score += 0.5
        # Prefer smaller files (easier to include)
        if f.size_bytes < 10000:
            score += 0.3
        # Priority files
        priority_names = {"main", "app", "index", "auth", "api", "config", "settings", "routes", "models", "utils"}
        if any(p in fname_lower for p in priority_names):
            score += 1.0

        return score

    scored = sorted(files, key=relevance_score, reverse=True)

    context_parts = [f"=== Project: {project.name} ===\n"]
    files_used = []
    total_chars = 0

    for pf in scored:
        if total_chars >= max_chars:
            break
        if pf.size_bytes == 0 or not pf.language:
            continue
        # Skip sensitive files in automatic context building unless explicitly requested
        if not (active_file_path and pf.relative_path == active_file_path) and is_sensitive_file(pf.filename, pf.relative_path):
            continue
        try:
            content = read_project_file(project, pf.relative_path)
            snippet = content[:3000] if len(content) > 3000 else content
            entry = f"\n--- File: {pf.relative_path} ({pf.language}) ---\n{snippet}\n"
            if total_chars + len(entry) > max_chars:
                break
            context_parts.append(entry)
            files_used.append(pf.relative_path)
            total_chars += len(entry)
        except Exception as e:
            logger.debug(f"Could not read {pf.relative_path}: {e}")

    return "\n".join(context_parts), files_used
