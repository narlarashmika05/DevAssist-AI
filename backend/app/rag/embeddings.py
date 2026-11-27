"""Steps 4 + 6: text -> vectors with a local sentence-transformers model.

all-MiniLM-L6-v2: 384 dimensions, ~90 MB, fast on CPU, free, offline.
Vectors are L2-normalised, so inner product == cosine similarity.
"""
import logging
import threading
from functools import lru_cache

from langchain_core.embeddings import Embeddings

from app.core.config import settings

logger = logging.getLogger(__name__)


class LocalEmbeddings(Embeddings):
    def __init__(self, model_name: str):
        self.model_name = model_name
        self._model = None
        self._lock = threading.Lock()

    @property
    def model(self):
        if self._model is None:
            with self._lock:
                if self._model is None:
                    from sentence_transformers import SentenceTransformer
                    logger.info("Loading embedding model %s", self.model_name)
                    self._model = SentenceTransformer(self.model_name, device="cpu")
        return self._model

    @property
    def dimension(self) -> int:
        getter = getattr(self.model, "get_embedding_dimension", None) or \
            self.model.get_sentence_embedding_dimension
        return getter()

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        vecs = self.model.encode(texts, batch_size=32, normalize_embeddings=True,
                                 show_progress_bar=False, convert_to_numpy=True)
        return vecs.astype("float32").tolist()

    def embed_query(self, text: str) -> list[float]:
        return self.embed_documents([text])[0]


class Reranker:
    """Cross-encoder: reads (question, passage) together and scores relevance.
    More accurate than vector similarity, but slower, so we only rerank the
    top candidates that vector search already found."""

    def __init__(self, model_name: str):
        self.model_name = model_name
        self._model = None
        self._lock = threading.Lock()

    def score(self, query: str, passages: list[str]) -> list[float]:
        if self._model is None:
            with self._lock:
                if self._model is None:
                    from sentence_transformers import CrossEncoder
                    logger.info("Loading reranker %s", self.model_name)
                    self._model = CrossEncoder(self.model_name, device="cpu")
        return [float(s) for s in self._model.predict([(query, p) for p in passages])]


@lru_cache
def get_embeddings() -> LocalEmbeddings:
    return LocalEmbeddings(settings.EMBEDDING_MODEL)


@lru_cache
def get_reranker() -> Reranker:
    return Reranker(settings.RERANKER_MODEL)
