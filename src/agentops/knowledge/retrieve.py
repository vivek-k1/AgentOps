from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from agentops.db.models import Document, DocumentChunk
from agentops.knowledge.embed import cosine, embed_text
from agentops.knowledge.injection import fence, flag_injection


def hybrid_search(
    db: Session,
    workspace_id: str,
    knowledge_base_id: str | None,
    query: str,
    k: int = 5,
) -> list[dict]:
    ws = uuid.UUID(workspace_id)
    stmt = select(DocumentChunk).where(DocumentChunk.workspace_id == ws)
    if knowledge_base_id:
        stmt = stmt.where(DocumentChunk.knowledge_base_id == uuid.UUID(knowledge_base_id))
    chunks = list(db.scalars(stmt).all())
    qvec = embed_text(query)
    qterms = set(query.lower().split())
    scored = []
    for c in chunks:
        vec = list(c.embedding) if c.embedding is not None else []
        vscore = cosine(qvec, vec)
        terms = set((c.content_tsv or c.content).lower().split())
        overlap = len(qterms & terms) / max(1, len(qterms))
        rrf = vscore + 0.3 * overlap
        if c.metadata_.get("injection_suspect") or flag_injection(c.content):
            rrf -= 0.5
        scored.append((rrf, c))
    scored.sort(key=lambda x: x[0], reverse=True)
    top = scored[: max(k * 2, 8)]
    # simple rerank: query term density
    def rerank_key(item: tuple[float, DocumentChunk]) -> float:
        _, c = item
        return item[0] + 0.1 * (c.content.lower().count(query.lower().split()[0]) if query else 0)

    top.sort(key=rerank_key, reverse=True)
    results = []
    for i, (score, c) in enumerate(top[:k]):
        doc = db.get(Document, c.document_id)
        results.append(
            {
                "id": i,
                "document_id": str(c.document_id),
                "filename": doc.filename if doc else "unknown",
                "chunk_index": c.chunk_index,
                "score": round(float(score), 4),
                "excerpt": c.content[:400],
                "injection_suspect": bool(c.metadata_.get("injection_suspect")),
                "fenced": fence(c.content[:800]),
            }
        )
    return results
