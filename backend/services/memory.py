"""
Conversation memory service — manages chat history in SQLite.
"""
import uuid
import logging
from datetime import datetime
from typing import List, Optional
from sqlalchemy.orm import Session
from backend.database.models import Conversation, Message

logger = logging.getLogger(__name__)


def create_conversation(db: Session, title: str = "New Conversation", mode: str = "chat") -> Conversation:
    conv = Conversation(
        id=str(uuid.uuid4()),
        title=title,
        mode=mode,
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow(),
    )
    db.add(conv)
    db.commit()
    db.refresh(conv)
    return conv


def get_conversation(db: Session, conversation_id: str) -> Optional[Conversation]:
    return db.query(Conversation).filter(Conversation.id == conversation_id).first()


def get_all_conversations(db: Session, limit: int = 100) -> List[Conversation]:
    return (
        db.query(Conversation)
        .order_by(Conversation.updated_at.desc())
        .limit(limit)
        .all()
    )


def update_conversation_title(db: Session, conversation_id: str, title: str) -> Optional[Conversation]:
    conv = get_conversation(db, conversation_id)
    if not conv:
        return None
    conv.title = title
    conv.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(conv)
    return conv


def delete_conversation(db: Session, conversation_id: str) -> bool:
    conv = get_conversation(db, conversation_id)
    if not conv:
        return False
    db.delete(conv)
    db.commit()
    return True


def add_message(
    db: Session,
    conversation_id: str,
    role: str,
    content: str,
    tool_calls=None,
    tool_call_id: Optional[str] = None,
) -> Message:
    msg = Message(
        id=str(uuid.uuid4()),
        conversation_id=conversation_id,
        role=role,
        content=content,
        tool_calls=tool_calls,
        tool_call_id=tool_call_id,
        created_at=datetime.utcnow(),
    )
    db.add(msg)
    # Update conversation timestamp
    conv = get_conversation(db, conversation_id)
    if conv:
        conv.updated_at = datetime.utcnow()
        # Auto-title from first user message
        if role == "user" and conv.title == "New Conversation":
            snippet = content[:60].strip()
            conv.title = snippet + ("..." if len(content) > 60 else "")
    db.commit()
    db.refresh(msg)
    return msg


def get_messages(db: Session, conversation_id: str) -> List[Message]:
    return (
        db.query(Message)
        .filter(Message.conversation_id == conversation_id)
        .order_by(Message.created_at.asc())
        .all()
    )


def get_messages_for_api(db: Session, conversation_id: str) -> List[dict]:
    """Format messages for the OpenAI-compatible API."""
    messages = get_messages(db, conversation_id)
    result = []
    for msg in messages:
        if msg.role == "tool":
            result.append({
                "role": "tool",
                "content": msg.content,
                "tool_call_id": msg.tool_call_id or "unknown",
            })
        else:
            entry = {"role": msg.role, "content": msg.content}
            if msg.tool_calls:
                entry["tool_calls"] = msg.tool_calls
            result.append(entry)
    return result


def clear_messages(db: Session, conversation_id: str) -> bool:
    db.query(Message).filter(Message.conversation_id == conversation_id).delete()
    conv = get_conversation(db, conversation_id)
    if conv:
        conv.title = "New Conversation"
        conv.updated_at = datetime.utcnow()
    db.commit()
    return True
