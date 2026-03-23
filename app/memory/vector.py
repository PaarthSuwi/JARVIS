"""
Vector Memory — Optional Semantic Search
------------------------------------------
Provides similarity-based retrieval of past conversations.
Requires ENABLE_VECTOR_MEMORY=true and chromadb installed.

If unavailable, all methods are graceful no-ops.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class VectorMemory:
    """Semantic vector store built on ChromaDB (optional)."""

    def __init__(self) -> None:
        self._client = None
        self._collection = None
        self._available = False

        settings = get_settings()
        if not settings.enable_vector_memory:
            logger.debug("[VectorMemory] disabled — skipping init")
            return

        try:
            import chromadb
            from chromadb.config import Settings as ChromaSettings

            self._client = chromadb.PersistentClient(
                path=settings.vector_db_path,
                settings=ChromaSettings(anonymized_telemetry=False),
            )
            self._collection = self._client.get_or_create_collection(
                name="jarvis_memory",
                metadata={"hnsw:space": "cosine"},
            )
            self._available = True
            logger.info(f"[VectorMemory] Initialised at {settings.vector_db_path}")
        except ImportError:
            logger.warning(
                "[VectorMemory] chromadb not installed — vector search disabled. "
                "Install with: pip install chromadb"
            )
        except Exception as exc:
            logger.error(f"[VectorMemory] Init failed: {exc}")

    @property
    def available(self) -> bool:
        return self._available

    async def add_memory(
        self,
        memory_id: str,
        text: str,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> None:
        """Store a text fragment with optional metadata."""
        if not self._available or not self._collection:
            return
        try:
            self._collection.upsert(
                ids=[memory_id],
                documents=[text],
                metadatas=[metadata or {}],
            )
        except Exception as exc:
            logger.error(f"[VectorMemory] add_memory failed: {exc}")

    async def search(
        self,
        query: str,
        top_k: int = 5,
        where: Optional[Dict[str, Any]] = None,
    ) -> List[Dict[str, Any]]:
        """Return top-k semantically similar memories."""
        if not self._available or not self._collection:
            return []
        try:
            results = self._collection.query(
                query_texts=[query],
                n_results=top_k,
                where=where,
            )
            items = []
            for i, doc in enumerate(results.get("documents", [[]])[0]):
                items.append(
                    {
                        "id": results["ids"][0][i],
                        "text": doc,
                        "metadata": results.get("metadatas", [[]])[0][i] if results.get("metadatas") else {},
                        "distance": results.get("distances", [[]])[0][i] if results.get("distances") else 0.0,
                    }
                )
            return items
        except Exception as exc:
            logger.error(f"[VectorMemory] search failed: {exc}")
            return []

    async def delete_memory(self, memory_id: str) -> None:
        if not self._available or not self._collection:
            return
        try:
            self._collection.delete(ids=[memory_id])
        except Exception as exc:
            logger.error(f"[VectorMemory] delete failed: {exc}")
