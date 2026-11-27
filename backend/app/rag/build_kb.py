"""CLI: rebuild the shared knowledge-base index.

    cd backend
    python -m app.rag.build_kb
"""
from app.core.logging import setup_logging
from app.rag.pipeline import build_knowledge_base


def main() -> None:
    setup_logging("INFO")
    stats = build_knowledge_base()
    total = sum(stats.values())
    print(f"Indexed {total} chunks from {len(stats)} files:")
    for subject, n in stats.items():
        print(f"  {subject:<12} {n:>4} chunks")


if __name__ == "__main__":
    main()
