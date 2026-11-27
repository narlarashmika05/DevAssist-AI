"""Steps 6-8: semantic search with metadata filtering and quality controls.

Quality controls, in order:
  - metadata filter   (explicit subject / selected documents)
  - score threshold   (drop chunks below RAG_MIN_SCORE cosine similarity)
  - subject boost     (small bonus when chunk subject == detected question subject)
  - de-duplication    (identical text from overlapping chunks / re-uploads)
  - cross-encoder rerank of the survivors, then keep top_k
Result: the LLM only sees passages that are actually about the question;
if nothing passes, it gets no context at all (no irrelevant noise).
"""
import hashlib
import logging
import re
from dataclasses import asdict, dataclass
from typing import Literal

from app.core.config import settings
from app.rag.embeddings import get_embeddings, get_reranker
from app.rag.vector_store import get_vector_store, user_namespace

logger = logging.getLogger(__name__)

Scope = Literal["all", "kb", "documents"]


@dataclass
class RetrievedChunk:
    text: str
    score: float                  # cosine similarity (+ subject boost)
    scope: str                    # "kb" | "document"
    source: str                   # file name shown to the user
    page: int | None = None
    section: str | None = None
    subject: str | None = None
    document_id: int | None = None
    chunk_index: int | None = None
    rerank_score: float | None = None

    def to_dict(self) -> dict:
        return asdict(self)


def _fingerprint(text: str) -> str:
    norm = re.sub(r"\s+", " ", text.lower()).strip()
    return hashlib.sha1(norm.encode()).hexdigest()


def _to_chunk(doc, score: float) -> RetrievedChunk:
    md = doc.metadata
    return RetrievedChunk(
        text=doc.page_content, score=float(score), scope=md.get("scope", "kb"),
        source=md.get("source", "unknown"), page=md.get("page"), section=md.get("section"),
        subject=md.get("subject"), document_id=md.get("document_id"),
        chunk_index=md.get("chunk_index"),
    )


def retrieve(
    query: str,
    user_id: int,
    *,
    scope: Scope = "all",
    subject: str | None = None,
    document_ids: list[int] | None = None,
    detected_subject: str | None = None,
    top_k: int | None = None,
    min_score: float | None = None,
    rerank: bool | None = None,
) -> list[RetrievedChunk]:
    top_k = top_k or settings.RAG_TOP_K
    min_score = settings.RAG_MIN_SCORE if min_score is None else min_score
    rerank = settings.RAG_RERANK if rerank is None else rerank
    fetch_k = settings.RAG_FETCH_K
    store = get_vector_store()

    # Step 6: question -> vector (same model as the documents)
    qvec = get_embeddings().embed_query(query)

    # Step 7: search each relevant index, with metadata filters (step 8a)
    candidates: list[RetrievedChunk] = []
    if scope in ("all", "kb") and not document_ids:
        kb_filter = (lambda md: md.get("subject") == subject) if subject else None
        candidates += [_to_chunk(d, s) for d, s in
                       store.search("kb", qvec, k=fetch_k, fetch_k=fetch_k * 3,
                                    filter=kb_filter)]
    if scope in ("all", "documents"):
        wanted = set(document_ids or [])

        def doc_filter(md: dict) -> bool:
            if md.get("user_id") != user_id:          # defence in depth
                return False
            if wanted and md.get("document_id") not in wanted:
                return False
            if subject and md.get("subject") and md.get("subject") != subject:
                return False
            return True

        candidates += [_to_chunk(d, s) for d, s in
                       store.search(user_namespace(user_id), qvec, k=fetch_k,
                                    fetch_k=fetch_k * 3, filter=doc_filter)]

    # Step 8b: threshold + boost + dedupe
    seen: set[str] = set()
    kept: list[RetrievedChunk] = []
    for c in sorted(candidates, key=lambda c: c.score, reverse=True):
        if c.score < min_score:
            continue
        fp = _fingerprint(c.text)
        if fp in seen:
            continue
        seen.add(fp)
        if detected_subject and c.subject == detected_subject:
            c.score += settings.RAG_SUBJECT_BOOST
        kept.append(c)
    kept.sort(key=lambda c: c.score, reverse=True)
    kept = kept[: max(top_k * 3, top_k)]

    # Step 8c: rerank survivors with a cross-encoder
    if rerank and len(kept) > 1:
        try:
            scores = get_reranker().score(query, [c.text for c in kept])
            for c, s in zip(kept, scores):
                c.rerank_score = round(s, 4)
            kept.sort(key=lambda c: c.rerank_score, reverse=True)
        except Exception as exc:  # reranker is an optimisation; never fail the request
            logger.warning("Rerank skipped: %r", exc)

    for c in kept:
        c.score = round(c.score, 4)
    result = kept[:top_k]
    logger.info("RAG: %d candidates -> %d kept -> %d returned (scope=%s, subject=%s)",
                len(candidates), len(kept), len(result), scope, subject)
    return result
