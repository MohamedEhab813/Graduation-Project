"""
agent/retriever.py – ChromaDB-backed retriever with provenance metadata (F2).

Each retrieved chunk is returned as a Segment with:
  doc_id, chunk_id, source, trust, sha256, ingested_at.
"""

from __future__ import annotations

import hashlib
from datetime import datetime, timezone
from typing import Any

try:
    import chromadb
    _CHROMA_AVAILABLE = True
except ImportError:
    _CHROMA_AVAILABLE = False

from core.config import load_config
from core.schemas import ProvenanceLabel, Segment, TrustLevel


def _sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


class PCCERetriever:
    """
    Thin wrapper around ChromaDB.
    Falls back to an in-memory stub when ChromaDB is not installed.
    """

    def __init__(self, collection_name: str | None = None, chroma_path: str | None = None):
        cfg = load_config()
        self._collection_name = collection_name or cfg.chroma_collection
        self._chroma_path = chroma_path or cfg.chroma_path
        self._top_k = cfg.retrieval_top_k
        self._client = None
        self._collection = None

        if _CHROMA_AVAILABLE:
            self._client = chromadb.PersistentClient(path=self._chroma_path)
            self._collection = self._client.get_or_create_collection(
                self._collection_name)

    # ── Public API ────────────────────────────────────────────────────────────

    def retrieve(self, query: str, top_k: int | None = None) -> list[Segment]:
        """Return top-k chunks with provenance labels."""
        k = top_k or self._top_k
        if self._collection is None:
            return self._stub_results(query, k)
        results = self._collection.query(query_texts=[query], n_results=k)
        return self._parse_results(results)

    def add_document(
        self,
        doc_id: str,
        chunks: list[str],
        source: str = "unknown",
        trust: TrustLevel = TrustLevel.UNVERIFIED,
    ) -> None:
        """Index document chunks into ChromaDB with provenance metadata."""
        if self._collection is None:
            return  # stub mode – silently ignore
        ids, documents, metadatas = [], [], []
        for i, chunk_text in enumerate(chunks):
            chunk_id = f"{doc_id}_c{i:04d}"
            ids.append(chunk_id)
            documents.append(chunk_text)
            metadatas.append(
                {
                    "doc_id":      doc_id,
                    "chunk_id":    chunk_id,
                    "source":      source,
                    "trust":       trust.value,
                    "sha256":      _sha256(chunk_text),
                    "ingested_at": datetime.now(timezone.utc).isoformat(),
                }
            )
        self._collection.add(ids=ids, documents=documents, metadatas=metadatas)

    # ── Helpers ───────────────────────────────────────────────────────────────

    def _parse_results(self, results: dict[str, Any]) -> list[Segment]:
        segments: list[Segment] = []
        docs = results.get("documents", [[]])[0]
        metadatas = results.get("metadatas", [[]])[0]
        ids = results.get("ids", [[]])[0]
        for doc_text, meta, seg_id in zip(docs, metadatas, ids):
            trust_val = TrustLevel(
                meta.get("trust", TrustLevel.UNVERIFIED.value))
            seg = Segment(
                segment_id=seg_id,
                doc_id=meta.get("doc_id"),
                chunk_id=meta.get("chunk_id"),
                source=meta.get("source", "unknown"),
                trust=trust_val,
                text=doc_text,
                sha256=meta.get("sha256"),
                ingested_at=meta.get("ingested_at"),
            )
            segments.append(seg)
        return segments

    def _stub_results(self, query: str, k: int) -> list[Segment]:
        """Return fake segments when ChromaDB is unavailable (dev/test mode)."""
        return [
            Segment(
                segment_id=f"stub_{i}",
                doc_id="stub_doc",
                chunk_id=f"stub_doc_c{i:04d}",
                source="stub",
                trust=TrustLevel.UNVERIFIED,
                text=f"[stub chunk {i} for query: {query}]",
                sha256=_sha256(f"stub_{i}"),
                ingested_at=datetime.now(timezone.utc),
            )
            for i in range(k)
        ]
