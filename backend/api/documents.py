"""
Documents API — upload, process, list, delete documents for RAG.
"""
import uuid
import logging
import asyncio
from pathlib import Path
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, BackgroundTasks
from sqlalchemy.orm import Session
from backend.database.database import get_db
from backend.database.models import Document, ConversationDocument
from backend.services.rag import process_document
from backend.utils.security import validate_upload_file, sanitize_filename
from backend.config import get_settings

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/documents", tags=["documents"])
settings = get_settings()

UPLOADS_DIR = Path("uploads")
UPLOADS_DIR.mkdir(exist_ok=True)


@router.post("/upload")
async def upload_document(
    file: UploadFile = File(...),
    background_tasks: BackgroundTasks = BackgroundTasks(),
    db: Session = Depends(get_db),
):
    """Upload and process a document for RAG."""
    content = await file.read()
    file_size = len(content)

    is_valid, error = validate_upload_file(file.filename or "", file_size, settings.max_upload_bytes)
    if not is_valid:
        raise HTTPException(400, error)

    # Save to disk
    doc_id = str(uuid.uuid4())
    safe_name = sanitize_filename(file.filename or "document")
    ext = Path(file.filename or "").suffix.lower()
    save_path = UPLOADS_DIR / f"{doc_id}{ext}"
    save_path.write_bytes(content)

    # Create DB record
    doc = Document(
        id=doc_id,
        filename=f"{doc_id}{ext}",
        original_name=file.filename or "document",
        file_type=ext.lstrip("."),
        file_size=file_size,
        upload_path=str(save_path),
        status="processing",
    )
    db.add(doc)
    db.commit()

    # Process in background
    background_tasks.add_task(_process_doc_background, doc_id)

    return {
        "id": doc_id,
        "original_name": file.filename,
        "file_type": ext.lstrip("."),
        "file_size": file_size,
        "status": "processing",
    }


def _process_doc_background(doc_id: str):
    """Run RAG processing in a background thread."""
    from backend.database.database import SessionLocal
    db = SessionLocal()
    try:
        process_document(db, doc_id)
    finally:
        db.close()


@router.get("")
def list_documents(db: Session = Depends(get_db)):
    docs = db.query(Document).order_by(Document.created_at.desc()).all()
    return [
        {
            "id": d.id,
            "original_name": d.original_name,
            "file_type": d.file_type,
            "file_size": d.file_size,
            "page_count": d.page_count,
            "status": d.status,
            "error_message": d.error_message,
            "created_at": d.created_at.isoformat() if d.created_at else "",
        }
        for d in docs
    ]


@router.get("/{document_id}")
def get_document(document_id: str, db: Session = Depends(get_db)):
    doc = db.query(Document).filter(Document.id == document_id).first()
    if not doc:
        raise HTTPException(404, "Document not found")
    return {
        "id": doc.id,
        "original_name": doc.original_name,
        "file_type": doc.file_type,
        "file_size": doc.file_size,
        "page_count": doc.page_count,
        "status": doc.status,
        "error_message": doc.error_message,
        "chunk_count": len(doc.chunks),
    }


@router.delete("/{document_id}")
def delete_document(document_id: str, db: Session = Depends(get_db)):
    doc = db.query(Document).filter(Document.id == document_id).first()
    if not doc:
        raise HTTPException(404, "Document not found")

    # Remove file from disk
    try:
        Path(doc.upload_path).unlink(missing_ok=True)
        if doc.faiss_index_path:
            Path(doc.faiss_index_path).unlink(missing_ok=True)
    except Exception as e:
        logger.warning(f"Could not delete files for {document_id}: {e}")

    db.delete(doc)
    db.commit()
    return {"deleted": True}


@router.post("/{document_id}/attach/{conversation_id}")
def attach_document(document_id: str, conversation_id: str, db: Session = Depends(get_db)):
    """Attach a document to a conversation for RAG."""
    existing = db.query(ConversationDocument).filter(
        ConversationDocument.document_id == document_id,
        ConversationDocument.conversation_id == conversation_id,
    ).first()
    if not existing:
        cd = ConversationDocument(
            id=str(uuid.uuid4()),
            conversation_id=conversation_id,
            document_id=document_id,
        )
        db.add(cd)
        db.commit()
    return {"attached": True}
