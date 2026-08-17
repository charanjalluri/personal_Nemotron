"""
Projects API — upload, analyze, and browse code projects.
"""
import uuid
import logging
from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, BackgroundTasks
from sqlalchemy.orm import Session
from backend.database.database import get_db
from backend.database.models import Project, ProjectFile
from backend.services.project_analyzer import extract_project, get_project_tree, build_project_context, read_project_file
from backend.services.nemotron import chat_completion
from backend.utils.security import validate_project_file, sanitize_filename
from backend.config import get_settings
from pydantic import BaseModel
from typing import Optional

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/projects", tags=["projects"])
settings = get_settings()

PROJECTS_UPLOAD_DIR = Path("uploads/projects")
PROJECTS_UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


class AnalyzeRequest(BaseModel):
    query: str
    conversation_id: Optional[str] = None
    active_file_path: Optional[str] = None


@router.post("/upload")
async def upload_project(
    file: UploadFile = File(...),
    background_tasks: BackgroundTasks = BackgroundTasks(),
    db: Session = Depends(get_db),
):
    """Upload a ZIP project or single code file."""
    content = await file.read()
    file_size = len(content)

    is_valid, error = validate_project_file(file.filename or "", file_size, settings.max_project_bytes)
    if not is_valid:
        raise HTTPException(400, error)

    ext = Path(file.filename or "").suffix.lower()
    upload_id = str(uuid.uuid4())
    save_path = PROJECTS_UPLOAD_DIR / f"{upload_id}{ext}"
    save_path.write_bytes(content)

    project_name = Path(file.filename or "project").stem

    # Extract in background
    background_tasks.add_task(_extract_background, str(save_path), project_name, upload_id)

    return {
        "upload_id": upload_id,
        "name": project_name,
        "status": "processing",
        "message": "Project is being extracted and analyzed. Check /api/projects/{id} for status.",
    }


def _extract_background(file_path: str, project_name: str, upload_id: str):
    from backend.database.database import SessionLocal
    db = SessionLocal()
    try:
        extract_project(file_path, project_name, db, project_id=upload_id)
    finally:
        db.close()


@router.get("")
def list_projects(db: Session = Depends(get_db)):
    projects = db.query(Project).order_by(Project.created_at.desc()).all()
    return [
        {
            "id": p.id,
            "name": p.name,
            "original_filename": p.original_filename,
            "file_count": p.file_count,
            "total_size": p.total_size,
            "languages": p.languages,
            "status": p.status,
            "created_at": p.created_at.isoformat() if p.created_at else "",
        }
        for p in projects
    ]


@router.get("/{project_id}")
def get_project(project_id: str, db: Session = Depends(get_db)):
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(404, "Project not found")
    tree = get_project_tree(db, project_id)
    return tree


@router.get("/{project_id}/files")
def list_project_files(project_id: str, db: Session = Depends(get_db)):
    files = db.query(ProjectFile).filter(ProjectFile.project_id == project_id).all()
    return [
        {
            "id": f.id,
            "path": f.relative_path,
            "filename": f.filename,
            "language": f.language,
            "size": f.size_bytes,
            "lines": f.line_count,
        }
        for f in files
    ]


@router.get("/{project_id}/file")
def get_file_content(project_id: str, path: str, db: Session = Depends(get_db)):
    """Read a specific file from the project."""
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(404, "Project not found")
    try:
        content = read_project_file(project, path)
        return {"path": path, "content": content}
    except PermissionError as e:
        raise HTTPException(403, str(e))
    except FileNotFoundError as e:
        raise HTTPException(404, str(e))


@router.post("/{project_id}/analyze")
async def analyze_project(project_id: str, req: AnalyzeRequest, db: Session = Depends(get_db)):
    """Analyze the project with Nemotron."""
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(404, "Project not found")
    if project.status != "ready":
        raise HTTPException(400, f"Project not ready (status: {project.status})")

    context, files_used = build_project_context(db, project, req.query, active_file_path=req.active_file_path)

    system_prompt = f"""You are an expert software engineer analyzing a code project.
Project: {project.name}
Languages: {', '.join(project.languages or [])}
Files: {project.file_count}

{context}

Analyze the code thoroughly based on the user's question. Be specific and reference actual code."""

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": req.query},
    ]

    # Include conversation history if provided
    if req.conversation_id:
        from backend.services.memory import get_messages_for_api, add_message, get_conversation, create_conversation
        conv = get_conversation(db, req.conversation_id)
        if not conv:
            conv = create_conversation(db, mode="code")
        add_message(db, conv.id, "user", req.query)
        hist = get_messages_for_api(db, conv.id)
        # Replace with history (excluding the just-added user message to avoid duplication)
        messages = [{"role": "system", "content": system_prompt}] + hist[:-1] + [{"role": "user", "content": req.query}]

    try:
        response = await chat_completion(messages)
        if not isinstance(response, str):
            response = response.content or ""
    except ValueError as e:
        raise HTTPException(503, str(e))

    if req.conversation_id:
        from backend.services.memory import add_message
        add_message(db, req.conversation_id, "assistant", response)

    return {
        "response": response,
        "files_used": files_used,
        "project_id": project_id,
    }


@router.delete("/{project_id}")
def delete_project(project_id: str, db: Session = Depends(get_db)):
    import shutil
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(404, "Project not found")
    try:
        shutil.rmtree(project.extract_path, ignore_errors=True)
    except Exception as e:
        logger.warning(f"Could not remove project files: {e}")
    db.delete(project)
    db.commit()
    return {"deleted": True}
