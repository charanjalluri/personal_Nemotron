"""
Conversations API — CRUD for conversation management.
"""
import logging
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel
from sqlalchemy.orm import Session
from backend.database.database import get_db
from backend.database.models import Conversation, Message
from backend.services import memory
from backend.utils.export import export_to_markdown, export_to_txt, export_to_json, export_to_pdf

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/conversations", tags=["conversations"])


class ConversationOut(BaseModel):
    id: str
    title: str
    mode: str
    created_at: str
    updated_at: str
    message_count: int = 0

    class Config:
        from_attributes = True


class RenameRequest(BaseModel):
    title: str


@router.get("", response_model=List[dict])
def list_conversations(db: Session = Depends(get_db)):
    convs = memory.get_all_conversations(db)
    result = []
    for c in convs:
        result.append({
            "id": c.id,
            "title": c.title,
            "mode": c.mode,
            "created_at": c.created_at.isoformat() if c.created_at else "",
            "updated_at": c.updated_at.isoformat() if c.updated_at else "",
            "message_count": len(c.messages),
        })
    return result


@router.post("")
def create_conversation(mode: str = "chat", db: Session = Depends(get_db)):
    conv = memory.create_conversation(db, mode=mode)
    return {
        "id": conv.id,
        "title": conv.title,
        "mode": conv.mode,
        "created_at": conv.created_at.isoformat(),
        "updated_at": conv.updated_at.isoformat(),
    }


@router.get("/{conversation_id}")
def get_conversation(conversation_id: str, db: Session = Depends(get_db)):
    conv = memory.get_conversation(db, conversation_id)
    if not conv:
        raise HTTPException(404, "Conversation not found")
    msgs = memory.get_messages(db, conversation_id)
    return {
        "id": conv.id,
        "title": conv.title,
        "mode": conv.mode,
        "created_at": conv.created_at.isoformat(),
        "updated_at": conv.updated_at.isoformat(),
        "messages": [
            {
                "id": m.id,
                "role": m.role,
                "content": m.content,
                "created_at": m.created_at.isoformat(),
            }
            for m in msgs if m.role != "system"
        ],
    }


@router.patch("/{conversation_id}/rename")
def rename_conversation(conversation_id: str, req: RenameRequest, db: Session = Depends(get_db)):
    conv = memory.update_conversation_title(db, conversation_id, req.title.strip()[:255])
    if not conv:
        raise HTTPException(404, "Conversation not found")
    return {"id": conv.id, "title": conv.title}


@router.delete("/{conversation_id}")
def delete_conversation(conversation_id: str, db: Session = Depends(get_db)):
    success = memory.delete_conversation(db, conversation_id)
    if not success:
        raise HTTPException(404, "Conversation not found")
    return {"deleted": True}


@router.delete("/{conversation_id}/messages")
def clear_conversation(conversation_id: str, db: Session = Depends(get_db)):
    conv = memory.get_conversation(db, conversation_id)
    if not conv:
        raise HTTPException(404, "Conversation not found")
    memory.clear_messages(db, conversation_id)
    return {"cleared": True}


@router.get("/{conversation_id}/export/{format}")
def export_conversation(conversation_id: str, format: str, db: Session = Depends(get_db)):
    """Export conversation as txt, md, json, or pdf."""
    conv = memory.get_conversation(db, conversation_id)
    if not conv:
        raise HTTPException(404, "Conversation not found")

    msgs = memory.get_messages(db, conversation_id)
    conv_dict = {
        "id": conv.id,
        "title": conv.title,
        "created_at": conv.created_at.isoformat() if conv.created_at else "",
    }
    msgs_list = [
        {"role": m.role, "content": m.content, "created_at": m.created_at.isoformat()}
        for m in msgs
    ]

    if format == "md":
        content = export_to_markdown(conv_dict, msgs_list)
        return Response(content=content, media_type="text/markdown",
                        headers={"Content-Disposition": f'attachment; filename="{conv.title}.md"'})
    elif format == "txt":
        content = export_to_txt(conv_dict, msgs_list)
        return Response(content=content, media_type="text/plain",
                        headers={"Content-Disposition": f'attachment; filename="{conv.title}.txt"'})
    elif format == "json":
        content = export_to_json(conv_dict, msgs_list)
        return Response(content=content, media_type="application/json",
                        headers={"Content-Disposition": f'attachment; filename="{conv.title}.json"'})
    elif format == "pdf":
        try:
            pdf_bytes = export_to_pdf(conv_dict, msgs_list)
            return Response(content=pdf_bytes, media_type="application/pdf",
                            headers={"Content-Disposition": f'attachment; filename="{conv.title}.pdf"'})
        except Exception as e:
            raise HTTPException(500, f"PDF export failed: {e}")
    else:
        raise HTTPException(400, f"Unknown export format: {format}")
