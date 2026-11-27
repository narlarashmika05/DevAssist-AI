"""Steps 1-2: load files and extract clean text, one Document per page/section."""
import re
from pathlib import Path

from langchain_core.documents import Document

SUPPORTED_EXTENSIONS = {".pdf": "application/pdf", ".md": "text/markdown",
                        ".txt": "text/plain"}


class ExtractionError(Exception):
    """The file could not be turned into text (corrupt, encrypted, scanned...)."""


def clean_text(text: str) -> str:
    text = text.replace("\x00", "")
    text = re.sub(r"(\w)-\n(\w)", r"\1\2", text)       # re-join hyphenated line breaks
    text = re.sub(r"[ \t\f\v]+", " ", text)              # collapse spaces
    text = re.sub(r" *\n *", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)               # max one blank line
    return text.strip()


def load_pdf(path: Path) -> list[Document]:
    from pypdf import PdfReader
    from pypdf.errors import PdfReadError

    try:
        reader = PdfReader(str(path))
        if reader.is_encrypted:
            try:
                reader.decrypt("")
            except Exception as exc:
                raise ExtractionError("PDF is password-protected") from exc
        pages = []
        for i, page in enumerate(reader.pages, start=1):
            text = clean_text(page.extract_text() or "")
            if text:
                pages.append(Document(page_content=text, metadata={"page": i}))
    except ExtractionError:
        raise
    except (PdfReadError, ValueError, KeyError, OSError) as exc:
        raise ExtractionError(f"Could not read PDF: {exc}") from exc

    if not pages:
        raise ExtractionError("No extractable text found (is it a scanned/image-only PDF?)")
    for d in pages:
        d.metadata["page_count"] = len(reader.pages)
    return pages


def _read_text(path: Path) -> str:
    raw = path.read_bytes()
    for enc in ("utf-8-sig", "utf-16", "latin-1"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    raise ExtractionError("Unsupported text encoding")  # pragma: no cover


def split_markdown_sections(text: str) -> tuple[str | None, list[tuple[str | None, str]]]:
    """Returns (document title, [(section heading, section body), ...]).

    Splitting on headings first keeps each chunk inside one topic and lets us
    show "section" in source citations.
    """
    title = None
    m = re.search(r"^# (.+)$", text, re.MULTILINE)
    if m:
        title = m.group(1).strip()
    sections: list[tuple[str | None, str]] = []
    current, buf = None, []
    for line in text.splitlines():
        h = re.match(r"^(##|###) (.+)$", line)
        if h:
            if "".join(buf).strip():
                sections.append((current, "\n".join(buf)))
            current, buf = h.group(2).strip(), []
        elif line.startswith("# "):
            continue
        else:
            buf.append(line)
    if "".join(buf).strip():
        sections.append((current, "\n".join(buf)))
    return title, sections


def load_text_file(path: Path) -> list[Document]:
    text = _read_text(path)
    if path.suffix.lower() == ".md":
        title, sections = split_markdown_sections(text)
        docs = [
            Document(page_content=clean_text(body),
                     metadata={"section": heading, "title": title, "page": None})
            for heading, body in sections if clean_text(body)
        ]
    else:
        cleaned = clean_text(text)
        docs = [Document(page_content=cleaned, metadata={"page": None})] if cleaned else []
    if not docs:
        raise ExtractionError("The file contains no text")
    return docs


def load_file(path: Path) -> list[Document]:
    ext = path.suffix.lower()
    if ext not in SUPPORTED_EXTENSIONS:
        raise ExtractionError(f"Unsupported file type '{ext}'")
    return load_pdf(path) if ext == ".pdf" else load_text_file(path)
