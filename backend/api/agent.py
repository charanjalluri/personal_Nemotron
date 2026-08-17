"""
Agent API — AI developer agent endpoints.
"""
import logging
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session
from backend.database.database import get_db
from backend.database.models import Project
from backend.services.agent import run_agent_step, apply_file_change
from backend.services.memory import add_message, get_messages_for_api, get_conversation, create_conversation

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/agent", tags=["agent"])


class AgentRequest(BaseModel):
    message: str
    conversation_id: Optional[str] = None
    project_id: Optional[str] = None


class ApprovalRequest(BaseModel):
    conversation_id: str
    project_id: str
    proposal_index: int
    approved: bool


@router.post("/run")
async def run_agent(req: AgentRequest, db: Session = Depends(get_db)):
    """Run the AI agent for one step."""
    if not req.message.strip():
        raise HTTPException(400, "Message cannot be empty")

    # Get or create conversation
    if req.conversation_id:
        conv = get_conversation(db, req.conversation_id)
        if not conv:
            raise HTTPException(404, "Conversation not found")
    else:
        conv = create_conversation(db, mode="agent")

    # Load project if specified
    project = None
    if req.project_id:
        project = db.query(Project).filter(Project.id == req.project_id).first()
        if not project:
            raise HTTPException(404, "Project not found")

    # Add user message
    add_message(db, conv.id, "user", req.message)

    # Build message history
    api_messages = get_messages_for_api(db, conv.id)

    # Run agent step
    result = await run_agent_step(api_messages, project, db, conv.id)

    # Save assistant response
    response_content = result.get("content", "")
    if response_content:
        add_message(db, conv.id, "assistant", response_content)

    # Save tool results as tool messages
    for tr in result.get("tool_results", []):
        add_message(
            db, conv.id, "tool",
            tr["content"],
            tool_call_id=tr.get("tool_call_id"),
        )

    return {
        "conversation_id": conv.id,
        "type": result["type"],
        "content": result.get("content", ""),
        "tool_calls": result.get("tool_calls", []),
        "proposals": result.get("proposals", []),
    }


@router.post("/approve")
async def approve_proposal(req: ApprovalRequest, db: Session = Depends(get_db)):
    """Apply or reject a file modification proposal."""
    project = db.query(Project).filter(Project.id == req.project_id).first()
    if not project:
        raise HTTPException(404, "Project not found")

    if not req.approved:
        add_message(db, req.conversation_id, "user",
                    "I rejected your proposed change. Please suggest an alternative approach.")
        return {"applied": False, "message": "Proposal rejected."}

    # The proposals are stored in the session; for now the frontend re-sends the proposal data
    # This is a simplified approval flow — in production you'd store proposals in DB
    return {"applied": True, "message": "Approval recorded. Please resend with the proposal content."}


@router.post("/apply")
async def apply_proposal(
    project_id: str,
    file_path: str,
    new_content: str,
    conversation_id: str,
    db: Session = Depends(get_db),
):
    """Apply an approved file change."""
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(404, "Project not found")

    try:
        apply_file_change(project, file_path, new_content)
        add_message(
            db, conversation_id, "user",
            f"✅ Change applied to {file_path}. Please verify and run tests."
        )
        return {"applied": True, "file": file_path}
    except PermissionError as e:
        raise HTTPException(403, str(e))
    except Exception as e:
        raise HTTPException(500, str(e))
