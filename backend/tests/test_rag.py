"""Modules 4 + 5: loading, chunking, embedding, FAISS retrieval quality."""
import pytest
from langchain_core.documents import Document

from app.rag.embeddings import get_embeddings
from app.rag.loader import ExtractionError, clean_text, load_file, split_markdown_sections
from app.rag.retriever import retrieve
from app.rag.splitter import split_documents
from app.rag.vector_store import VectorStoreManager
from tests.utils import make_pdf


# ---------- steps 1-3: load, extract, split ----------

def test_clean_text_normalises_whitespace_and_hyphenation():
    assert clean_text("data-\nbase   systems\n\n\n\nare  fun\x00") == "database systems\n\nare fun"


def test_markdown_sections_keep_headings():
    title, sections = split_markdown_sections(
        "# Title\n\n## First\nalpha text\n\n## Second\nbeta text\n")
    assert title == "Title"
    assert [h for h, _ in sections] == ["First", "Second"]


def test_pdf_loader_extracts_text_per_page(tmp_path):
    path = tmp_path / "doc.pdf"
    path.write_bytes(make_pdf(["Page one talks about stacks.", "Page two covers queues."]))
    pages = load_file(path)
    assert [p.metadata["page"] for p in pages] == [1, 2]
    assert "stacks" in pages[0].page_content and "queues" in pages[1].page_content


def test_loader_rejects_empty_and_unknown_files(tmp_path):
    empty = tmp_path / "empty.txt"
    empty.write_text("   \n ")
    with pytest.raises(ExtractionError):
        load_file(empty)
    other = tmp_path / "x.docx"
    other.write_text("hello")
    with pytest.raises(ExtractionError):
        load_file(other)


def test_splitter_overlaps_and_indexes_chunks():
    text = " ".join(f"Sentence number {i} about binary trees." for i in range(200))
    chunks = split_documents([Document(page_content=text, metadata={"page": 3})],
                             chunk_size=300, overlap=60)
    assert len(chunks) > 5
    assert all(len(c.page_content) <= 300 for c in chunks)
    assert [c.metadata["chunk_index"] for c in chunks] == list(range(len(chunks)))
    assert all(c.metadata["page"] == 3 for c in chunks)
    # overlap: the end of chunk 0 reappears at the start of chunk 1
    assert chunks[0].page_content[-30:].split()[-1] in chunks[1].page_content


# ---------- step 4: embeddings ----------

def test_embeddings_are_normalised_and_semantic():
    emb = get_embeddings()
    a, b, c = emb.embed_documents([
        "How do I reverse a linked list?",
        "Reversing a singly linked list iteratively with prev and next pointers",
        "The weather in Paris is rainy today",
    ])
    dot = lambda x, y: sum(i * j for i, j in zip(x, y))  # noqa: E731
    assert abs(dot(a, a) - 1.0) < 1e-3                  # unit length
    assert dot(a, b) > dot(a, c) + 0.2                  # related >> unrelated


# ---------- step 5: vector store ----------

def test_vector_store_add_search_delete_persist(tmp_path):
    vs = VectorStoreManager(tmp_path, get_embeddings())
    docs = [Document(page_content=t, metadata={"user_id": 1, "document_id": 9, "chunk_index": i})
            for i, t in enumerate(["Quick sort picks a pivot and partitions the array.",
                                   "TCP uses a three-way handshake to open connections."])]
    vs.add("user_1", docs, ["doc9-0", "doc9-1"])
    assert vs.count("user_1") == 2

    q = get_embeddings().embed_query("how does quicksort partition?")
    hits = vs.search("user_1", q, k=1, fetch_k=5)
    assert "Quick sort" in hits[0][0].page_content

    # Persistence: a new manager reads the index from disk
    vs2 = VectorStoreManager(tmp_path, get_embeddings())
    assert vs2.count("user_1") == 2

    assert vs.delete("user_1", ["doc9-0"]) == 1
    assert vs.count("user_1") == 1
    assert vs.delete("user_1", ["doc9-1"]) == 1
    assert vs.count("user_1") == 0 and not (tmp_path / "user_1").exists()


def test_vector_store_rejects_path_traversal(tmp_path):
    vs = VectorStoreManager(tmp_path, get_embeddings())
    with pytest.raises(ValueError):
        vs.count("../../etc")


# ---------- steps 6-8: retrieval quality on the real knowledge base ----------

@pytest.mark.parametrize("question,expected_subject", [
    ("What are the four necessary conditions for a deadlock?", "os"),
    ("Explain the TCP three-way handshake", "networks"),
    ("What is the difference between WHERE and HAVING?", "sql"),
    ("Explain 2NF, 3NF and BCNF normalisation", "dbms"),
    ("When does useEffect run and how do I clean it up?", "react"),
    ("What is the GIL in Python and when should I use multiprocessing?", "python"),
    ("Difference between unique_ptr and shared_ptr", "cpp"),
    ("How does Floyd's cycle detection algorithm work in a linked list?", "dsa"),
    ("What is a closure in JavaScript?", "javascript"),
    ("Why must I override hashCode when I override equals?", "java"),
    ("What causes a segmentation fault and how do malloc and free work?", "c"),
])
def test_kb_retrieval_finds_the_right_subject(kb_index, question, expected_subject):
    results = retrieve(question, user_id=1, scope="kb", top_k=3)
    assert results, f"no results for {question!r}"
    assert results[0].subject == expected_subject, [(r.subject, r.score) for r in results]
    assert results[0].scope == "kb" and results[0].source == f"{expected_subject}.md"


def test_irrelevant_question_returns_no_context(kb_index):
    assert retrieve("Best recipe for Neapolitan pizza dough with fresh basil",
                    user_id=1, scope="kb") == []


def test_subject_filter_is_strict(kb_index):
    results = retrieve("deadlock", user_id=1, scope="kb", subject="dbms", top_k=5)
    assert results and all(r.subject == "dbms" for r in results)


def test_results_are_deduplicated_and_limited(kb_index):
    results = retrieve("binary search tree traversal", user_id=1, scope="kb", top_k=4)
    texts = [r.text for r in results]
    assert len(texts) == len(set(texts)) <= 4
    assert all(r.rerank_score is not None for r in results)   # reranker ran
