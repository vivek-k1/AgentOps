from __future__ import annotations

import uuid
from pathlib import Path

from sqlalchemy.orm import Session

from agentops.core.config import settings
from agentops.db.models import Document, DocumentChunk
from agentops.knowledge.embed import chunk_text, embed_text
from agentops.knowledge.injection import flag_injection


def ingest_document(db: Session, document_id: uuid.UUID) -> None:
    doc = db.get(Document, document_id)
    if doc is None:
        return
    doc.status = "processing"
    db.flush()
    path = Path(doc.storage_path)
    try:
        text = _extract(path, doc.content_type)
        parts = chunk_text(text)
        db.query(DocumentChunk).filter(DocumentChunk.document_id == doc.id).delete()
        for i, part in enumerate(parts):
            suspect = flag_injection(part)
            db.add(
                DocumentChunk(
                    workspace_id=doc.workspace_id,
                    document_id=doc.id,
                    knowledge_base_id=doc.knowledge_base_id,
                    chunk_index=i,
                    content=part,
                    metadata_={"injection_suspect": suspect, "filename": doc.filename},
                    embedding=embed_text(part),
                    content_tsv=part.lower(),
                )
            )
        doc.chunk_count = len(parts)
        doc.status = "ready"
        doc.failure_reason = None
        db.flush()
    except Exception as e:
        doc.status = "failed"
        doc.failure_reason = str(e)[:500]
        db.flush()


def _extract(path: Path, content_type: str) -> str:
    raw = path.read_bytes()
    if len(raw) > settings.max_upload_bytes:
        raise ValueError("File exceeds size limit")
    if content_type == "application/pdf":
        from io import BytesIO

        from pypdf import PdfReader

        reader = PdfReader(BytesIO(raw))
        return "\n".join(page.extract_text() or "" for page in reader.pages)
    return raw.decode("utf-8", errors="replace")
