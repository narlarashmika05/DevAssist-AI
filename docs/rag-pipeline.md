# The RAG pipeline, step by step

**RAG (Retrieval-Augmented Generation)** means: before asking the LLM, find the passages
that are relevant to the question and put them into the prompt. The model then answers
from real documentation instead of only from memory, and can cite where it found the facts.

| # | Step | File | What happens |
|---|---|---|---|
| 1 | Load documents | `rag/loader.py` | `load_file()` dispatches on extension: PDF via `pypdf`, `.md`/`.txt` read with encoding fallback. |
| 2 | Extract text | `rag/loader.py` | One LangChain `Document` per PDF page (with `page` metadata) or per Markdown section (with `section`). `clean_text()` collapses whitespace and re-joins hyphenated line breaks. Scanned or encrypted PDFs raise `ExtractionError` (HTTP 422). |
| 3 | Split into chunks | `rag/splitter.py` | `RecursiveCharacterTextSplitter` (900 characters, 150 overlap) tries paragraph → code fence → line → sentence boundaries. Heading text is prefixed so each chunk is self-describing. Tiny fragments are dropped. |
| 4 | Generate embeddings | `rag/embeddings.py` | `all-MiniLM-L6-v2` turns each chunk into a 384-dimensional vector, normalised to length 1. |
| 5 | Store in FAISS | `rag/vector_store.py` | `IndexFlatIP` (exact inner-product search; on unit vectors inner product = cosine similarity). Namespaces: `kb` (shared) and `user_<id>` (private). Saved to `data/faiss/`. Vector ids `doc{id}-{n}` allow deleting a document's vectors. |
| 6 | Embed the question | `rag/retriever.py` | The same model embeds the query, so questions and chunks live in the same vector space. |
| 7 | Similarity search | `rag/retriever.py` | Top `RAG_FETCH_K` (20) nearest chunks from each relevant index. |
| 8 | Retrieve relevant chunks | `rag/retriever.py` | Metadata filter → cosine threshold (`RAG_MIN_SCORE` 0.35) → +0.05 boost when the chunk's subject matches the question's detected subject → de-duplication → cross-encoder rerank (`ms-marco-MiniLM-L-6-v2`) → top `RAG_TOP_K` (4). |
| 9 | Pass context to Gemini | `ai/prompts.py` | Chunks become a `CONTEXT:` block labelled `[S1] (file, page N, section "…")`. The system prompt tells the model to cite labels and to say when the documents don't cover the question. |
| 10 | Generate the answer | `services/chat_service.py` | Gemini answers. Sources are stored with the message and flagged `cited` when the answer contains `[S#]`. The UI shows them under the answer. |

## Keeping irrelevant context out

- **Threshold:** chunks under 0.35 cosine similarity are discarded. An off-topic question (e.g. a pizza recipe) gets *no* context, so the model isn't distracted (tested in `test_rag.py`).
- **Strict filters:** `subject` (KB) and `document_ids` / `scope` restrict which chunks are eligible at all.
- **Reranking:** a cross-encoder reads question and passage *together*, which is more precise than comparing two independent vectors. It runs only on the ~12 survivors, so it stays fast.
- **De-duplication:** overlapping chunks or re-uploaded files never take two context slots.

## Measured retrieval quality

`tests/test_rag.py::test_kb_retrieval_finds_the_right_subject` asks 11 questions (one per subject) and
requires the top-ranked chunk to come from the correct subject file. All 11 pass with the default settings.

## Rebuilding the knowledge base

```bash
cd backend
python -m app.rag.build_kb      # re-indexes knowledge_base/*.md (file name = subject)
```

Add a subject by adding `knowledge_base/<subject>.md` with `## Section` headings, then rebuild.
