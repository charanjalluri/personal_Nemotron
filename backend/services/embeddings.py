"""
Embedding service using sentence-transformers.
Uses all-MiniLM-L6-v2 — lightweight, fast, runs on CPU.
NOT using Nemotron for embeddings (too expensive for RAG).
"""
import logging
import numpy as np
from typing import List
from functools import lru_cache

logger = logging.getLogger(__name__)


@lru_cache(maxsize=1)
def get_embedding_model():
    """Load the embedding model once and cache it."""
    from sentence_transformers import SentenceTransformer
    from backend.config import get_settings
    settings = get_settings()
    logger.info(f"Loading embedding model: {settings.embedding_model}")
    model = SentenceTransformer(settings.embedding_model)
    logger.info("Embedding model loaded.")
    return model


def embed_texts(texts: List[str]) -> np.ndarray:
    """
    Embed a list of texts.
    Returns shape (n, embedding_dim) float32 array.
    """
    if not texts:
        return np.array([]).reshape(0, 384)
    model = get_embedding_model()
    embeddings = model.encode(texts, show_progress_bar=False, convert_to_numpy=True)
    return embeddings.astype(np.float32)


def embed_query(query: str) -> np.ndarray:
    """Embed a single query string. Returns shape (1, dim)."""
    return embed_texts([query])


def get_embedding_dim() -> int:
    """Return embedding dimension for FAISS index creation."""
    model = get_embedding_model()
    return model.get_sentence_embedding_dimension()
