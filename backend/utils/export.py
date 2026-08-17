"""
Export utility — serialize conversations to TXT, Markdown, JSON, PDF.
"""
import json
import logging
from datetime import datetime
from typing import List, Dict, Any
from pathlib import Path

logger = logging.getLogger(__name__)


def export_to_markdown(conversation: Dict, messages: List[Dict]) -> str:
    """Export conversation as Markdown."""
    title = conversation.get("title", "Conversation")
    created = conversation.get("created_at", "")
    model = "nvidia/nemotron-3-super-120b-a12b"

    lines = [
        f"# {title}",
        f"",
        f"**Model:** {model}  ",
        f"**Date:** {created}  ",
        f"",
        "---",
        "",
    ]

    for msg in messages:
        role = msg.get("role", "")
        content = msg.get("content", "")
        ts = msg.get("created_at", "")

        if role == "user":
            lines.append(f"## 👤 You")
        elif role == "assistant":
            lines.append(f"## 🤖 Nemotron")
        elif role == "system":
            continue
        else:
            lines.append(f"## {role}")

        if ts:
            lines.append(f"*{ts}*")
        lines.append("")
        lines.append(content)
        lines.append("")
        lines.append("---")
        lines.append("")

    return "\n".join(lines)


def export_to_txt(conversation: Dict, messages: List[Dict]) -> str:
    """Export conversation as plain text."""
    title = conversation.get("title", "Conversation")
    lines = [
        f"=== {title} ===",
        f"Model: nvidia/nemotron-3-super-120b-a12b",
        f"Date: {conversation.get('created_at', '')}",
        "=" * 50,
        "",
    ]
    for msg in messages:
        role = msg.get("role", "")
        if role == "system":
            continue
        content = msg.get("content", "")
        ts = msg.get("created_at", "")
        label = "You" if role == "user" else "Nemotron"
        lines.append(f"[{label}] {ts}")
        lines.append(content)
        lines.append("-" * 40)
        lines.append("")
    return "\n".join(lines)


def export_to_json(conversation: Dict, messages: List[Dict]) -> str:
    """Export conversation as JSON."""
    data = {
        "conversation": conversation,
        "messages": [m for m in messages if m.get("role") != "system"],
        "model": "nvidia/nemotron-3-super-120b-a12b",
        "exported_at": datetime.utcnow().isoformat(),
    }
    return json.dumps(data, indent=2, default=str)


def export_to_pdf(conversation: Dict, messages: List[Dict]) -> bytes:
    """Export conversation as PDF using reportlab."""
    try:
        from reportlab.lib.pagesizes import letter
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import inch
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, HRFlowable
        from reportlab.lib import colors
        import io

        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=letter,
                                rightMargin=inch, leftMargin=inch,
                                topMargin=inch, bottomMargin=inch)

        styles = getSampleStyleSheet()
        title_style = styles["Title"]
        body_style = styles["BodyText"]
        body_style.wordWrap = "LTR"

        story = []
        title = conversation.get("title", "Conversation")
        story.append(Paragraph(title, title_style))
        story.append(Paragraph(f"Model: nvidia/nemotron-3-super-120b-a12b", styles["Normal"]))
        story.append(Spacer(1, 0.2 * inch))
        story.append(HRFlowable(width="100%"))
        story.append(Spacer(1, 0.2 * inch))

        for msg in messages:
            role = msg.get("role", "")
            if role == "system":
                continue
            content = msg.get("content", "")
            label = "You:" if role == "user" else "Nemotron:"
            story.append(Paragraph(f"<b>{label}</b>", body_style))
            # Escape HTML chars
            safe_content = content.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            story.append(Paragraph(safe_content[:3000], body_style))
            story.append(Spacer(1, 0.1 * inch))

        doc.build(story)
        return buffer.getvalue()
    except Exception as e:
        logger.error(f"PDF export failed: {e}")
        raise ValueError(f"PDF export failed: {e}")
