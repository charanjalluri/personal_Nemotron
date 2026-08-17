"""
Settings API — model parameters, theme, API status.
"""
import logging
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from backend.database.database import get_db
from backend.database.models import Settings as DBSettings
from backend.services.nemotron import verify_api_connection
from backend.config import get_settings

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/settings", tags=["settings"])
app_settings = get_settings()


class SettingsUpdate(BaseModel):
    temperature: float = Field(default=0.7, ge=0.0, le=2.0)
    top_p: float = Field(default=0.95, ge=0.0, le=1.0)
    max_tokens: int = Field(default=4096, ge=1, le=32768)
    reasoning_enabled: bool = False
    reasoning_budget: int = Field(default=1000, ge=100, le=10000)
    theme: str = "dark"
    system_prompt: str = Field(default="You are a helpful AI assistant powered by NVIDIA Nemotron.")


def _get_or_create_settings(db: Session) -> DBSettings:
    s = db.query(DBSettings).filter(DBSettings.id == 1).first()
    if not s:
        s = DBSettings(id=1)
        db.add(s)
        db.commit()
        db.refresh(s)
    return s


@router.get("")
def get_settings_endpoint(db: Session = Depends(get_db)):
    s = _get_or_create_settings(db)
    return {
        "temperature": s.temperature,
        "top_p": s.top_p,
        "max_tokens": s.max_tokens,
        "reasoning_enabled": s.reasoning_enabled,
        "reasoning_budget": s.reasoning_budget,
        "theme": s.theme,
        "system_prompt": s.system_prompt,
        "model": app_settings.nemotron_model,
        "api_base_url": app_settings.nvidia_base_url,
        # Never expose the actual API key
        "api_key_configured": bool(app_settings.nvidia_api_key),
    }


@router.put("")
def update_settings(req: SettingsUpdate, db: Session = Depends(get_db)):
    s = _get_or_create_settings(db)
    s.temperature = req.temperature
    s.top_p = req.top_p
    s.max_tokens = req.max_tokens
    s.reasoning_enabled = req.reasoning_enabled
    s.reasoning_budget = req.reasoning_budget
    s.theme = req.theme
    s.system_prompt = req.system_prompt
    db.commit()
    return {"updated": True}


@router.get("/api-status")
async def api_status():
    """Check NVIDIA API connectivity."""
    status = await verify_api_connection()
    return status


@router.post("/clear-data")
def clear_all_data(db: Session = Depends(get_db)):
    """Clear all conversations, messages, documents."""
    from backend.database.models import Conversation, Message, Document, DocumentChunk, ConversationDocument
    import shutil
    db.query(ConversationDocument).delete()
    db.query(DocumentChunk).delete()
    db.query(Message).delete()
    db.query(Conversation).delete()
    db.query(Document).delete()
    db.commit()
    # Clear uploads
    try:
        import shutil
        shutil.rmtree("uploads", ignore_errors=True)
        import os
        os.makedirs("uploads", exist_ok=True)
    except Exception:
        pass
    return {"cleared": True}
