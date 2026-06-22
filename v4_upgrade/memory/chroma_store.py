"""ChromaDB wrapper — thread-safe client singleton with collection management."""
from __future__ import annotations

import os
import threading
from pathlib import Path
from typing import Optional

# Lazy import: chromadb may not be installed
_chroma_client = None
_lock = threading.Lock()


def get_chroma_client(persist_dir: str = "./chroma_data"):
    """Get or create a persistent ChromaDB client."""
    global _chroma_client
    if _chroma_client is not None:
        return _chroma_client

    with _lock:
        if _chroma_client is not None:
            return _chroma_client

        try:
            import chromadb
            from chromadb.config import Settings

            persist_path = Path(persist_dir).resolve()
            persist_path.mkdir(parents=True, exist_ok=True)

            _chroma_client = chromadb.PersistentClient(
                path=str(persist_path),
                settings=Settings(anonymized_telemetry=False),
            )
            return _chroma_client
        except ImportError:
            return None
        except Exception as e:
            print(f"[Memory] Warning: ChromaDB init failed: {e}")
            return None


def get_or_create_collection(name: str, persist_dir: str = "./chroma_data"):
    """Get or create a named ChromaDB collection."""
    client = get_chroma_client(persist_dir)
    if client is None:
        return None
    try:
        return client.get_or_create_collection(name=name)
    except Exception as e:
        print(f"[Memory] Warning: Could not get collection '{name}': {e}")
        return None
