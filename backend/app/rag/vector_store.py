"""Step 5: FAISS vector indexes, one per namespace.

Namespaces:
  kb          shared, read-only knowledge base built from backend/knowledge_base/
  user_<id>   one private index per user for their uploaded documents

Per-user indexes give data isolation by construction: a search for user 7
physically cannot return a chunk from user 8's index.
"""
import logging
import re
import shutil
import threading
from collections.abc import Callable
from functools import lru_cache
from pathlib import Path

from langchain_community.docstore.in_memory import InMemoryDocstore
from langchain_community.vectorstores import FAISS
from langchain_community.vectorstores.utils import DistanceStrategy
from langchain_core.documents import Document

from app.core.config import settings
from app.rag.embeddings import LocalEmbeddings, get_embeddings

logger = logging.getLogger(__name__)

_NAMESPACE_RE = re.compile(r"^(kb|user_\d+)$")


def user_namespace(user_id: int) -> str:
    return f"user_{int(user_id)}"


class VectorStoreManager:
    def __init__(self, base_dir: Path, embeddings: LocalEmbeddings):
        self.base_dir = base_dir
        self.embeddings = embeddings
        self._stores: dict[str, FAISS] = {}
        self._locks: dict[str, threading.RLock] = {}
        self._global = threading.Lock()

    # ---------- helpers ----------
    def _check(self, ns: str) -> str:
        if not _NAMESPACE_RE.match(ns):          # blocks path traversal like "../x"
            raise ValueError(f"Invalid namespace {ns!r}")
        return ns

    def _path(self, ns: str) -> Path:
        return self.base_dir / self._check(ns)

    def _lock(self, ns: str) -> threading.RLock:
        with self._global:
            return self._locks.setdefault(ns, threading.RLock())

    def _new_store(self) -> FAISS:
        import faiss
        index = faiss.IndexFlatIP(self.embeddings.dimension)  # exact search, cosine via IP
        return FAISS(
            embedding_function=self.embeddings,
            index=index,
            docstore=InMemoryDocstore(),
            index_to_docstore_id={},
            distance_strategy=DistanceStrategy.MAX_INNER_PRODUCT,
        )

    def _load(self, ns: str) -> FAISS | None:
        if ns in self._stores:
            return self._stores[ns]
        path = self._path(ns)
        if not (path / "index.faiss").exists():
            return None
        # The pickle file is written only by this application into DATA_DIR,
        # never from user input, so deserialising it is safe here.
        store = FAISS.load_local(
            str(path), self.embeddings, allow_dangerous_deserialization=True,
            distance_strategy=DistanceStrategy.MAX_INNER_PRODUCT,
        )
        self._stores[ns] = store
        return store

    def _save(self, ns: str, store: FAISS) -> None:
        path = self._path(ns)
        path.mkdir(parents=True, exist_ok=True)
        store.save_local(str(path))

    # ---------- public API ----------
    def add(self, ns: str, docs: list[Document], ids: list[str]) -> int:
        if not docs:
            return 0
        vectors = self.embeddings.embed_documents([d.page_content for d in docs])
        with self._lock(ns):
            store = self._load(ns) or self._new_store()
            store.add_embeddings(
                text_embeddings=list(zip([d.page_content for d in docs], vectors)),
                metadatas=[d.metadata for d in docs],
                ids=ids,
            )
            self._stores[ns] = store
            self._save(ns, store)
        return len(docs)

    def delete(self, ns: str, ids: list[str]) -> int:
        with self._lock(ns):
            store = self._load(ns)
            if store is None:
                return 0
            existing = [i for i in ids if i in set(store.index_to_docstore_id.values())]
            if not existing:
                return 0
            store.delete(existing)
            if store.index.ntotal == 0:
                self.drop(ns)
            else:
                self._save(ns, store)
            return len(existing)

    def drop(self, ns: str) -> None:
        with self._lock(ns):
            self._stores.pop(ns, None)
            shutil.rmtree(self._path(ns), ignore_errors=True)

    def count(self, ns: str) -> int:
        with self._lock(ns):
            store = self._load(ns)
            return store.index.ntotal if store else 0

    def search(self, ns: str, query_vector: list[float], k: int, fetch_k: int,
               filter: Callable[[dict], bool] | None = None) -> list[tuple[Document, float]]:
        """Returns (document, cosine similarity) pairs, best first."""
        with self._lock(ns):
            store = self._load(ns)
            if store is None or store.index.ntotal == 0:
                return []
            return store.similarity_search_with_score_by_vector(
                query_vector, k=k, filter=filter, fetch_k=max(fetch_k, k)
            )

    def clear_cache(self) -> None:
        with self._global:
            self._stores.clear()


@lru_cache
def get_vector_store() -> VectorStoreManager:
    return VectorStoreManager(settings.DATA_DIR / "faiss", get_embeddings())
