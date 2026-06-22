"""Long-term memory — persistent visual fact storage across sessions."""
from __future__ import annotations

import json
import time
import hashlib
from typing import Dict, Any, List, Optional

from settings import get_config


class LongTermMemory:
    """Persistent, cross-session fact memory.

    Stores verified visual facts indexed by image feature descriptions.
    New similar images can retrieve historical conclusions as priors.
    """

    COLLECTION_NAME = "visual_facts_long_term"

    def __init__(self):
        self._collection = None
        cfg = get_config()
        if not cfg.memory.long_term_enabled:
            return

        try:
            from memory.chroma_store import get_or_create_collection
            coll = get_or_create_collection(
                name=self.COLLECTION_NAME,
                persist_dir=cfg.memory.persist_dir,
            )
            self._collection = coll
        except Exception as e:
            print(f"[Memory] Long-term memory unavailable: {e}")

    def store_verified_facts(
        self,
        facts: List[Dict[str, Any]],
        image_description: str,
        image_hash: Optional[str] = None,
    ) -> int:
        """Store verified facts from a completed analysis.

        Returns number of facts stored.
        """
        if self._collection is None:
            return 0

        # Filter to high-confidence facts only
        verified = [f for f in facts if f.get("confidence", 0) >= 0.6]
        if not verified:
            return 0

        stored = 0
        for f in verified:
            try:
                statement = f.get("statement", "")
                if not statement:
                    continue

                fact_id = _make_fact_id(statement)
                self._collection.upsert(
                    documents=[statement],
                    metadatas=[{
                        "source": f.get("source", ""),
                        "confidence": f.get("confidence", 0.0),
                        "image_description": image_description[:500],
                        "image_hash": image_hash or "",
                        "stored_at": time.time(),
                    }],
                    ids=[fact_id],
                )
                stored += 1
            except Exception:
                pass

        return stored

    def query_similar(
        self,
        query: str,
        n_results: int = 5,
    ) -> List[Dict[str, Any]]:
        """Find similar visual facts from past analyses.

        Args:
            query: A description of the current image/scene to match against.
            n_results: Max results to return.

        Returns:
            List of matching fact dicts.
        """
        if self._collection is None:
            return []

        try:
            results = self._collection.query(
                query_texts=[query],
                n_results=n_results,
            )
            records = []
            ids_list = results.get("ids", [[]])[0]
            docs_list = results.get("documents", [[]])[0]
            metas_list = results.get("metadatas", [[]])[0]

            for i, doc, meta in zip(ids_list, docs_list, metas_list):
                records.append({
                    "id": i,
                    "statement": doc,
                    "source": (meta or {}).get("source", ""),
                    "confidence": (meta or {}).get("confidence", 0.0),
                    "image_description": (meta or {}).get("image_description", ""),
                })
            return records
        except Exception:
            return []

    def get_prior_context(self, image_description: str) -> Optional[str]:
        """Build a context string from historical knowledge for the planner."""
        hits = self.query_similar(image_description, n_results=5)
        if not hits:
            return None

        lines = ["[Long-term memory] Historical conclusions from similar images:"]
        for h in hits:
            conf = h.get("confidence", 0.0)
            lines.append(f"- (confidence: {conf:.1f}) {h['statement']}")
        return "\n".join(lines)


def _make_fact_id(statement: str) -> str:
    h = hashlib.md5(statement.encode("utf-8")).hexdigest()[:12]
    return f"lt_{h}"
