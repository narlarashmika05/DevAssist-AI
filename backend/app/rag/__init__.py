"""Retrieval-Augmented Generation (RAG).

Pipeline (each step lives in its own module):
  1. load      loader.py        read PDF / Markdown / text files
  2. extract   loader.py        text per page + cleanup
  3. split     splitter.py      overlapping, heading-aware chunks
  4. embed     embeddings.py    sentence-transformers -> 384-d normalised vectors
  5. store     vector_store.py  FAISS (inner product == cosine on normalised vectors)
  6. embed q   retriever.py     same model embeds the user's question
  7. search    retriever.py     nearest-neighbour search in kb + user index
  8. filter    retriever.py     metadata filter, score threshold, dedupe, rerank
  9. prompt    ai/prompts.py    retrieved chunks -> labelled CONTEXT block
 10. generate  services/chat_service.py  Gemini answers using the context + cites [S1]...
"""
