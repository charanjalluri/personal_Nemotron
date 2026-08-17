"""
Document text extraction service.
Handles: PDF, TXT, MD, DOCX, CSV, JSON.
"""
import io
import csv
import json
import logging
from pathlib import Path
from typing import List, Dict, Any, Tuple

logger = logging.getLogger(__name__)


def extract_text(file_path: str, file_type: str) -> Tuple[str, int]:
    """
    Extract text from a file.
    Returns (text, page_count).
    """
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    ext = file_type.lower().lstrip(".")

    if ext == "pdf":
        return _extract_pdf(path)
    elif ext in ("txt", "md"):
        return _extract_text_file(path)
    elif ext == "docx":
        return _extract_docx(path)
    elif ext == "csv":
        return _extract_csv(path)
    elif ext == "json":
        return _extract_json(path)
    else:
        raise ValueError(f"Unsupported file type: {ext}")


def _extract_pdf(path: Path) -> Tuple[str, int]:
    """Extract text from PDF using PyMuPDF, preserving page numbers."""
    try:
        import fitz  # PyMuPDF
        doc = fitz.open(str(path))
        pages_text = []
        page_count = len(doc)

        for page_num in range(page_count):
            page = doc[page_num]
            text = page.get_text("text")
            if text.strip():
                pages_text.append(f"[Page {page_num + 1}]\n{text.strip()}")

        doc.close()

        if not pages_text:
            return ("[This PDF appears to be scanned or image-based and contains no extractable text. "
                    "Consider using an OCR tool first.]", page_count)

        return "\n\n".join(pages_text), page_count
    except Exception as e:
        logger.error(f"PDF extraction failed: {e}")
        raise ValueError(f"Failed to extract PDF: {str(e)}")


def _extract_text_file(path: Path) -> Tuple[str, int]:
    """Extract plain text or Markdown."""
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
        return text, 1
    except Exception as e:
        raise ValueError(f"Failed to read text file: {str(e)}")


def _extract_docx(path: Path) -> Tuple[str, int]:
    """Extract text from DOCX."""
    try:
        from docx import Document
        doc = Document(str(path))
        paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
        return "\n\n".join(paragraphs), 1
    except Exception as e:
        raise ValueError(f"Failed to extract DOCX: {str(e)}")


def _extract_csv(path: Path) -> Tuple[str, int]:
    """Convert CSV to readable text format."""
    try:
        rows = []
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            reader = csv.reader(f)
            for i, row in enumerate(reader):
                rows.append(" | ".join(row))
                if i > 2000:  # limit huge CSVs
                    rows.append("... (truncated at 2000 rows)")
                    break
        return "\n".join(rows), 1
    except Exception as e:
        raise ValueError(f"Failed to extract CSV: {str(e)}")


def _extract_json(path: Path) -> Tuple[str, int]:
    """Pretty-print JSON for readability."""
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            data = json.load(f)
        text = json.dumps(data, indent=2, ensure_ascii=False)
        # Limit size
        if len(text) > 500_000:
            text = text[:500_000] + "\n... (truncated)"
        return text, 1
    except Exception as e:
        raise ValueError(f"Failed to extract JSON: {str(e)}")


def chunk_text(text: str, chunk_size: int = 800, overlap: int = 100) -> List[Dict[str, Any]]:
    """
    Split text into overlapping chunks.
    Also extracts page numbers from [Page N] markers inserted during PDF extraction.
    Returns list of {text, page_number, char_start, char_end}.
    """
    chunks = []
    current_page = 1
    pos = 0
    text_len = len(text)

    while pos < text_len:
        end = min(pos + chunk_size, text_len)
        chunk_text_str = text[pos:end]

        # Detect page number from chunk
        import re
        page_matches = re.findall(r'\[Page (\d+)\]', chunk_text_str)
        if page_matches:
            current_page = int(page_matches[-1])

        chunks.append({
            "text": chunk_text_str,
            "page_number": current_page,
            "char_start": pos,
            "char_end": end,
        })
        pos = end - overlap if end < text_len else text_len

    return chunks
