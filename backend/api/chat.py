"""
Chat API — handles messages, streaming, history.
"""
import uuid
import json
import logging
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from backend.database.database import get_db
from backend.database.models import Settings as DBSettings, ConversationDocument, Document
from backend.services import memory, nemotron, rag
from backend.utils.security import sanitize_input

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/chat", tags=["chat"])


class ChatRequest(BaseModel):
    conversation_id: Optional[str] = None
    message: str = Field(..., min_length=1, max_length=32000)
    mode: str = "chat"  # chat | document | code | agent
    document_ids: Optional[List[str]] = None
    project_id: Optional[str] = None
    stream: bool = True


class ChatResponse(BaseModel):
    conversation_id: str
    message_id: str
    content: str
    role: str = "assistant"


def _get_system_prompt(db: Session, mode: str = "chat") -> str:
    s = db.query(DBSettings).filter(DBSettings.id == 1).first()
    base = s.system_prompt if s else "You are a helpful AI assistant powered by NVIDIA Nemotron."
    if mode == "code":
        base += "\n\nYou are also an expert software engineer. Analyze code thoroughly, identify bugs, suggest improvements, and explain your reasoning clearly."
    elif mode == "document":
        base += "\n\nAnswer based on provided document context. Always cite sources."
    elif mode == "agent":
        base += "\n\nYou are an AI developer agent. Create plans, use tools systematically, and ask for approval before modifying files."
    return base


@router.post("/send")
async def send_message(req: ChatRequest, db: Session = Depends(get_db)):
    """Non-streaming chat — returns full response."""
    message = sanitize_input(req.message)
    if not message:
        raise HTTPException(400, "Message cannot be empty")

    # Get or create conversation
    if req.conversation_id:
        conv = memory.get_conversation(db, req.conversation_id)
        if not conv:
            raise HTTPException(404, "Conversation not found")
    else:
        conv = memory.create_conversation(db, mode=req.mode)

    # Store user message
    user_msg = memory.add_message(db, conv.id, "user", message)

    # Build message history
    api_messages = [{"role": "system", "content": _get_system_prompt(db, req.mode)}]

    # RAG: inject document context if in document mode
    if req.mode == "document" and req.document_ids:
        chunks = rag.retrieve_relevant_chunks(db, req.document_ids, message)
        if chunks:
            context = rag.build_rag_context(chunks)
            sys_prompt = rag.build_rag_system_prompt(context)
            api_messages[0]["content"] = sys_prompt

    api_messages += memory.get_messages_for_api(db, conv.id)

    try:
        response_text = await nemotron.chat_completion(api_messages)
        if not isinstance(response_text, str):
            response_text = response_text.content or ""
    except ValueError as e:
        raise HTTPException(503, str(e))

    # Store assistant response
    ai_msg = memory.add_message(db, conv.id, "assistant", response_text)

    return {
        "conversation_id": conv.id,
        "message_id": ai_msg.id,
        "content": response_text,
        "role": "assistant",
    }


@router.post("/stream")
async def stream_message(req: ChatRequest, db: Session = Depends(get_db)):
    """
    Streaming chat via Server-Sent Events.
    The frontend connects to this endpoint and receives progressive tokens.
    """
    message = sanitize_input(req.message)
    if not message:
        raise HTTPException(400, "Message cannot be empty")

    # Get or create conversation
    if req.conversation_id:
        conv = memory.get_conversation(db, req.conversation_id)
        if not conv:
            raise HTTPException(404, "Conversation not found")
    else:
        conv = memory.create_conversation(db, mode=req.mode)

    # Store user message
    memory.add_message(db, conv.id, "user", message)

    # Build message history
    system_content = _get_system_prompt(db, req.mode)
    api_messages = [{"role": "system", "content": system_content}]

    # RAG context
    rag_chunks = []
    if req.mode == "document" and req.document_ids:
        rag_chunks = rag.retrieve_relevant_chunks(db, req.document_ids, message)
        if rag_chunks:
            context = rag.build_rag_context(rag_chunks)
            api_messages[0]["content"] = rag.build_rag_system_prompt(context)

    api_messages += memory.get_messages_for_api(db, conv.id)

    # Prepare SSE generator
    full_response = []
    conv_id = conv.id

    async def event_generator():
        nonlocal full_response
        # Send conversation ID first
        yield f"data: {json.dumps({'type': 'start', 'conversation_id': conv_id})}\n\n"

        # If RAG used, send citation info
        if rag_chunks:
            citations = [
                {"document": c["document_name"], "page": c.get("page_number")}
                for c in rag_chunks
            ]
            yield f"data: {json.dumps({'type': 'citations', 'citations': citations})}\n\n"

        try:
            async for chunk in nemotron.stream_chat_completion(api_messages):
                full_response.append(chunk)
                yield f"data: {json.dumps({'type': 'token', 'content': chunk})}\n\n"
        except Exception as e:
            yield f"data: {json.dumps({'type': 'error', 'message': str(e)})}\n\n"
            return

        # Save complete response to DB
        complete_text = "".join(full_response)
        if complete_text:
            from backend.database.database import SessionLocal
            save_db = SessionLocal()
            try:
                memory.add_message(save_db, conv_id, "assistant", complete_text)
            finally:
                save_db.close()

        yield f"data: {json.dumps({'type': 'done', 'conversation_id': conv_id})}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )
