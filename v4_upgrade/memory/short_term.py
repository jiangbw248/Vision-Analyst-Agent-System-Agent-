"""Short-term memory — session-scoped fact cache with ChromaDB."""
from __future__ import annotations

import json
import time
from typing import Dict, Any, List, Optional

from settings import get_config


class ShortTermMemory:
    """Session-scoped memory: stores facts from the current conversation.

    Uses ChromaDB for semantic retrieval within the session.
    Falls back to in-memory list if ChromaDB is unavailable.
    """

    def __init__(self, session_id: str):
        self.session_id = session_id
        self._facts: List[Dict[str, Any]] = []
        self._collection = None

        cfg = get_config()
        try:
            from memory.chroma_store import get_or_create_collection
            coll = get_or_create_collection(
                name=f"short_term_{session_id}",
                persist_dir=cfg.memory.persist_dir,
            )
            self._collection = coll
        except Exception:
            pass

    def add_fact(self, fact: Dict[str, Any]) -> None:
        """Store a fact with timestamp."""
        fact["stored_at"] = time.time()
        self._facts.append(fact)

        if self._collection is not None:
            try:
                statement = fact.get("statement", "")
                if statement:
                    self._collection.add(
                        documents=[statement],
                        metadatas=[{"source": fact.get("source", ""), "ts": time.time()}],
                        ids=[f"st_{time.time()}_{len(self._facts)}"],
                    )
            except Exception:
                pass

    def add_facts(self, facts: List[Dict[str, Any]]) -> None:
        """Store multiple facts."""
        for f in facts:
            self.add_fact(f)

    def query(self, query: str, n_results: int = 5) -> List[Dict[str, Any]]:
        """Retrieve relevant facts by semantic similarity."""
        if self._collection is not None and self._facts:
            try:
                results = self._collection.query(
                    query_texts=[query],
                    n_results=min(n_results, len(self._facts)),
                )
                ids = results.get("ids", [[]])[0]
                docs = results.get("documents", [[]])[0]
                return [{"id": i, "statement": d} for i, d in zip(ids, docs)]
            except Exception:
                pass

        # Fallback: keyword match
        keywords = set(query.lower().split())
        matched = []
        for f in self._facts:
            stmt = f.get("statement", "").lower()
            score = sum(1 for kw in keywords if kw in stmt)
            if score > 0:
                matched.append((score, f))
        matched.sort(key=lambda x: x[0], reverse=True)
        return [m[1] for m in matched[:n_results]]

    def get_context_string(self) -> Optional[str]:
        """Generate a context string for the planner."""
        if not self._facts:
            return None
        lines = ["Previously established facts in this session:"]
        for f in self._facts[-10:]:
            lines.append(f"- [{f.get('source', '')}] {f.get('statement', '')} "
                        f"(confidence: {f.get('confidence', '?')})")
        return "\n".join(lines)

    def clear(self) -> None:
        """Clear session memory."""
        self._facts.clear()
        if self._collection is not None:
            try:
                from memory.chroma_store import get_chroma_client
                client = get_chroma_client()
                if client:
                    client.delete_collection(name=f"short_term_{self.session_id}")
            except Exception:
                pass
