"""Step 3: split page/section Documents into overlapping chunks.

Why chunk? Embedding models represent ~a paragraph well, and the LLM prompt
should contain only the few passages that matter. Overlap keeps a sentence
that straddles a boundary present in both neighbouring chunks.
"""
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.core.config import settings


def make_splitter(chunk_size: int | None = None, overlap: int | None = None):
    return RecursiveCharacterTextSplitter(
        chunk_size=chunk_size or settings.CHUNK_SIZE,
        chunk_overlap=overlap if overlap is not None else settings.CHUNK_OVERLAP,
        # Try the biggest natural boundary first: paragraphs, code fences, lines, sentences.
        separators=["\n\n", "\n```", "\n", ". ", " ", ""],
        keep_separator=True,
    )


def split_documents(docs: list[Document], chunk_size: int | None = None,
                    overlap: int | None = None) -> list[Document]:
    chunks = make_splitter(chunk_size, overlap).split_documents(docs)
    out = []
    for i, c in enumerate(chunks):
        text = c.page_content.strip()
        if len(text) < 20:          # drop fragments like a lone heading or "}"
            continue
        md = dict(c.metadata)
        # Prefix the heading so the chunk is self-describing for embedding + citation.
        heading = " > ".join(x for x in (md.get("title"), md.get("section")) if x)
        content = f"{heading}\n{text}" if heading and not text.startswith(heading) else text
        md["chunk_index"] = len(out)
        out.append(Document(page_content=content, metadata=md))
    return out
