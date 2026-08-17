"""
RAG (Retrieval-Augmented Generation) service.
Pipeline: Document → Chunks → Embeddings → FAISS → Retrieve → Context → Nemotron
"""
import uuid
import logging
import numpy as np
from pathlib import Path
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from backend.config import get_settings
from backend.database.models import Document, DocumentChunk
from backend.services.embeddings import embed_texts, embed_query, get_embedding_dim
from backend.services.documents import extract_text, chunk_text

logger = logging.getLogger(__name__)
settings = get_settings()

FAISS_DIR = Path("data/faiss_indexes")
FAISS_DIR.mkdir(parents=True, exist_ok=True)


def get_faiss_path(document_id: str) -> Path:
    return FAISS_DIR / f"{document_id}.index"


def process_document(db: Session, document_id: str) -> bool:
    """
    Full RAG ingestion pipeline for a document:
    Extract → Chunk → Embed → Store in FAISS + DB
    """
    import faiss

    doc = db.query(Document).filter(Document.id == document_id).first()
    if not doc:
        logger.error(f"Document {document_id} not found")
        return False

    try:
        doc.status = "processing"
        db.commit()

        # 1. Extract text
        logger.info(f"Extracting text from {doc.original_name}")
        text, page_count = extract_text(doc.upload_path, doc.file_type)
        doc.page_count = page_count

        # 2. Chunk text
        logger.info(f"Chunking text ({len(text)} chars)")
        chunks = chunk_text(text, settings.chunk_size, settings.chunk_overlap)

        if not chunks:
            doc.status = "error"
            doc.error_message = "No text could be extracted from this document."
            db.commit()
            return False

        # 3. Build embeddings
        logger.info(f"Embedding {len(chunks)} chunks")
        texts = [c["text"] for c in chunks]
        embeddings = embed_texts(texts)

        # 4. Create FAISS index
        dim = get_embedding_dim()
        index = faiss.IndexFlatIP(dim)  # Inner product (cosine on normalized)
        faiss.normalize_L2(embeddings)
        index.add(embeddings)

        # 5. Save FAISS index
        faiss_path = get_faiss_path(document_id)
        faiss.write_index(index, str(faiss_path))
        doc.faiss_index_path = str(faiss_path)

        # 6. Save chunks to DB
        db.query(DocumentChunk).filter(DocumentChunk.document_id == document_id).delete()
        for i, chunk in enumerate(chunks):
            db_chunk = DocumentChunk(
                id=str(uuid.uuid4()),
                document_id=document_id,
                chunk_index=i,
                text=chunk["text"],
                page_number=chunk.get("page_number"),
                char_start=chunk.get("char_start"),
                char_end=chunk.get("char_end"),
            )
            db.add(db_chunk)

        doc.status = "ready"
        db.commit()
        logger.info(f"Document {doc.original_name} processed: {len(chunks)} chunks")
        return True

    except Exception as e:
        logger.error(f"Failed to process document {document_id}: {e}")
        doc.status = "error"
        doc.error_message = str(e)
        db.commit()
        return False


def retrieve_relevant_chunks(
    db: Session,
    document_ids: List[str],
    query: str,
    top_k: Optional[int] = None,
) -> List[Dict[str, Any]]:
    """
    Find the most relevant chunks across multiple documents for a query.
    Returns list of {text, page_number, document_name, score}.
    """
    import faiss

    k = top_k or settings.top_k_chunks
    query_vec = embed_query(query)
    faiss.normalize_L2(query_vec)

    all_results = []

    for doc_id in document_ids:
        doc = db.query(Document).filter(Document.id == doc_id, Document.status == "ready").first()
        if not doc or not doc.faiss_index_path:
            continue

        faiss_path = Path(doc.faiss_index_path)
        if not faiss_path.exists():
            continue

        try:
            index = faiss.read_index(str(faiss_path))
            scores, indices = index.search(query_vec, min(k, index.ntotal))

            chunks = (
                db.query(DocumentChunk)
                .filter(DocumentChunk.document_id == doc_id)
                .order_by(DocumentChunk.chunk_index)
                .all()
            )
            chunk_map = {c.chunk_index: c for c in chunks}

            for score, idx in zip(scores[0], indices[0]):
                if idx >= 0 and idx in chunk_map:
                    chunk = chunk_map[idx]
                    all_results.append({
                        "text": chunk.text,
                        "page_number": chunk.page_number,
                        "document_name": doc.original_name,
                        "document_id": doc_id,
                        "score": float(score),
                    })
        except Exception as e:
            logger.error(f"FAISS search failed for {doc_id}: {e}")
            continue

    # Sort by score descending, take top-k across all docs
    all_results.sort(key=lambda x: x["score"], reverse=True)
    return all_results[:k]


def build_rag_context(chunks: List[Dict[str, Any]]) -> str:
    """Format retrieved chunks into a context string for Nemotron."""
    if not chunks:
        return ""

    parts = ["=== Retrieved Document Context ===\n"]
    for i, chunk in enumerate(chunks, 1):
        citation = f"[Document: {chunk['document_name']}"
        if chunk.get("page_number"):
            citation += f", Page {chunk['page_number']}"
        citation += "]"
        parts.append(f"\n--- Context {i} {citation} ---\n{chunk['text']}")

    parts.append("\n=== End of Context ===")
    return "\n".join(parts)


def build_rag_system_prompt(context: str) -> str:
    """Build the system prompt for RAG mode."""
    return f"""You are a helpful AI assistant with access to document context.
Answer questions based on the provided document context below.
If the answer cannot be found in the documents, clearly state that.
Always cite your sources using the format: [Document: filename, Page N]

{context}"""
