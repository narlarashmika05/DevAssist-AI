"""Central logging setup. Call setup_logging() once at startup."""
import logging
import sys
from logging.handlers import RotatingFileHandler
from pathlib import Path

FORMAT = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"


def setup_logging(level: str = "INFO", log_file: str | None = None) -> None:
    root = logging.getLogger()
    root.handlers.clear()

    console = logging.StreamHandler(sys.stdout)
    console.setFormatter(logging.Formatter(FORMAT))
    root.addHandler(console)

    if log_file:  # optional rotating file log: 5 files x 5 MB
        Path(log_file).parent.mkdir(parents=True, exist_ok=True)
        fh = RotatingFileHandler(log_file, maxBytes=5 * 1024 * 1024, backupCount=5,
                                 encoding="utf-8")
        fh.setFormatter(logging.Formatter(FORMAT))
        root.addHandler(fh)

    root.setLevel(level.upper())
    # Keep third-party noise down.
    for noisy in ("sqlalchemy.engine", "httpx", "httpcore", "urllib3", "faiss",
                  "sentence_transformers", "google_genai", "multipart"):
        logging.getLogger(noisy).setLevel(logging.WARNING)
