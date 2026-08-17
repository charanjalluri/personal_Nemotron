"""
SQLAlchemy ORM models for the entire application.
"""
from datetime import datetime
from sqlalchemy import (
    Column, String, Text, Integer, Float, Boolean,
    DateTime, ForeignKey, JSON
)
from sqlalchemy.orm import relationship
from backend.database.database import Base


class Conversation(Base):
    __tablename__ = "conversations"

    id = Column(String(36), primary_key=True)
    title = Column(String(255), default="New Conversation")
    mode = Column(String(20), default="chat")  # chat | document | code | agent
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    messages = relationship("Message", back_populates="conversation", cascade="all, delete-orphan", order_by="Message.created_at")
    documents = relationship("ConversationDocument", back_populates="conversation", cascade="all, delete-orphan")


class Message(Base):
    __tablename__ = "messages"

    id = Column(String(36), primary_key=True)
    conversation_id = Column(String(36), ForeignKey("conversations.id"), nullable=False)
    role = Column(String(20), nullable=False)  # user | assistant | system | tool
    content = Column(Text, nullable=False)
    tool_calls = Column(JSON, nullable=True)
    tool_call_id = Column(String(100), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    conversation = relationship("Conversation", back_populates="messages")


class Document(Base):
    __tablename__ = "documents"

    id = Column(String(36), primary_key=True)
    filename = Column(String(255), nullable=False)
    original_name = Column(String(255), nullable=False)
    file_type = Column(String(20), nullable=False)
    file_size = Column(Integer, nullable=False)
    page_count = Column(Integer, default=0)
    status = Column(String(20), default="processing")  # processing | ready | error
    error_message = Column(Text, nullable=True)
    upload_path = Column(String(500), nullable=False)
    faiss_index_path = Column(String(500), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    chunks = relationship("DocumentChunk", back_populates="document", cascade="all, delete-orphan")
    conversations = relationship("ConversationDocument", back_populates="document", cascade="all, delete-orphan")


class DocumentChunk(Base):
    __tablename__ = "document_chunks"

    id = Column(String(36), primary_key=True)
    document_id = Column(String(36), ForeignKey("documents.id"), nullable=False)
    chunk_index = Column(Integer, nullable=False)
    text = Column(Text, nullable=False)
    page_number = Column(Integer, nullable=True)
    char_start = Column(Integer, nullable=True)
    char_end = Column(Integer, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    document = relationship("Document", back_populates="chunks")


class ConversationDocument(Base):
    """Links documents to conversations (many-to-many)."""
    __tablename__ = "conversation_documents"

    id = Column(String(36), primary_key=True)
    conversation_id = Column(String(36), ForeignKey("conversations.id"))
    document_id = Column(String(36), ForeignKey("documents.id"))
    attached_at = Column(DateTime, default=datetime.utcnow)

    conversation = relationship("Conversation", back_populates="documents")
    document = relationship("Document", back_populates="conversations")


class Project(Base):
    __tablename__ = "projects"

    id = Column(String(36), primary_key=True)
    name = Column(String(255), nullable=False)
    original_filename = Column(String(255), nullable=False)
    extract_path = Column(String(500), nullable=False)
    file_count = Column(Integer, default=0)
    total_size = Column(Integer, default=0)
    languages = Column(JSON, default=list)
    status = Column(String(20), default="processing")
    created_at = Column(DateTime, default=datetime.utcnow)

    files = relationship("ProjectFile", back_populates="project", cascade="all, delete-orphan")


class ProjectFile(Base):
    __tablename__ = "project_files"

    id = Column(String(36), primary_key=True)
    project_id = Column(String(36), ForeignKey("projects.id"), nullable=False)
    relative_path = Column(String(1000), nullable=False)
    filename = Column(String(255), nullable=False)
    extension = Column(String(20), nullable=True)
    size_bytes = Column(Integer, default=0)
    language = Column(String(50), nullable=True)
    line_count = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)

    project = relationship("Project", back_populates="files")


class ToolCallLog(Base):
    __tablename__ = "tool_call_logs"

    id = Column(String(36), primary_key=True)
    conversation_id = Column(String(36), nullable=True)
    tool_name = Column(String(100), nullable=False)
    arguments = Column(JSON, nullable=True)
    result_summary = Column(Text, nullable=True)
    success = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class Settings(Base):
    __tablename__ = "settings"

    id = Column(Integer, primary_key=True, default=1)
    temperature = Column(Float, default=0.7)
    top_p = Column(Float, default=0.95)
    max_tokens = Column(Integer, default=4096)
    reasoning_enabled = Column(Boolean, default=False)
    reasoning_budget = Column(Integer, default=1000)
    theme = Column(String(20), default="dark")
    system_prompt = Column(Text, default="You are a helpful, intelligent AI assistant powered by NVIDIA Nemotron. Provide accurate, well-structured, and detailed responses.")
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
