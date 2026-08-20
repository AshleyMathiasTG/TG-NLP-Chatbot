"""
Document RAG with a simple, dependency-free local vector store.

Why this exists
---------------
The previous implementation used `qdrant-client` against local file storage.
The pinned client and the on-disk format drifted apart and started rejecting
new optional fields (e.g. ``strict_mode_config``) with Pydantic
``extra_forbidden`` errors, blocking every upload. This module replaces that
backend with a tiny, self-contained vector store that:

* stores embeddings as a NumPy ``.npy`` array on disk;
* stores chunk metadata as JSON next to it;
* never imports Qdrant, so there are no Pydantic / version conflicts;
* keeps the exact same public API (``ingest_file``, ``search``,
  ``list_documents``, ``delete_document``, ``enabled``) so callers don't
  change.

Layout on disk
--------------
::

    backend/data/rag_store/
        catalog.json                  # list of {document_id, filename, ...}
        <document_id>/
            vectors.npy               # shape (n_chunks, dim), float32, L2-normalised
            chunks.json               # [{chunk_index, text, ...}, ...]
"""
from __future__ import annotations

import json
import logging
import os
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np

from app.config import llm_config, qdrant_config
from app.document_processor import (
    DEFAULT_STRATEGY,
    SUPPORTED_STRATEGIES,
    chunk_text,
    extract_text,
    normalize_strategy,
)

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Storage paths
# ---------------------------------------------------------------------------

_BACKEND_DIR = Path(__file__).resolve().parent.parent
_DEFAULT_STORE_DIR = _BACKEND_DIR / "data" / "rag_store"
STORE_DIR = Path(os.getenv("RAG_STORE_PATH", str(_DEFAULT_STORE_DIR)))
CATALOG_PATH = STORE_DIR / "catalog.json"


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _safe_doc_dir(document_id: str) -> Path:
    """Return the directory for a given document id; guards against path traversal."""
    if not document_id or any(c in document_id for c in ("/", "\\", "..")):
        raise ValueError(f"Invalid document_id: {document_id!r}")
    return STORE_DIR / document_id


# ---------------------------------------------------------------------------
# Vector store
# ---------------------------------------------------------------------------

@dataclass
class _DocumentBundle:
    document_id: str
    filename: str
    vectors: np.ndarray            # shape (n, dim), float32, L2-normalised
    chunks: List[Dict[str, Any]]   # parallel to vectors


def _l2_normalise(matrix: np.ndarray) -> np.ndarray:
    """L2-normalise rows so cosine similarity == dot product."""
    if matrix.size == 0:
        return matrix
    norms = np.linalg.norm(matrix, axis=1, keepdims=True)
    norms = np.where(norms == 0, 1.0, norms)
    return (matrix / norms).astype(np.float32, copy=False)


class LocalVectorStore:
    """Tiny on-disk vector store: one folder per document."""

    def __init__(self, root: Path):
        self.root = root
        self.root.mkdir(parents=True, exist_ok=True)
        # In-memory cache of loaded documents (lazy).
        self._cache: Dict[str, _DocumentBundle] = {}

    # ----- catalog ------------------------------------------------------------
    def _load_catalog(self) -> Dict[str, Any]:
        if not CATALOG_PATH.exists():
            return {"documents": []}
        try:
            return json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
        except Exception as e:  # noqa: BLE001
            logger.warning("Could not read RAG catalog: %s", e)
            return {"documents": []}

    def _save_catalog(self, catalog: Dict[str, Any]) -> None:
        CATALOG_PATH.parent.mkdir(parents=True, exist_ok=True)
        CATALOG_PATH.write_text(json.dumps(catalog, indent=2), encoding="utf-8")

    def list_documents(self) -> List[Dict[str, Any]]:
        return self._load_catalog().get("documents", [])

    # ----- ingest -------------------------------------------------------------
    def add_document(
        self,
        filename: str,
        chunks: List[str],
        vectors: List[List[float]],
        chunking_strategy: str,
    ) -> Dict[str, Any]:
        if len(chunks) != len(vectors):
            raise ValueError("chunks and vectors must have matching length")
        if not chunks:
            raise ValueError("No chunks to store")

        document_id = str(uuid.uuid4())
        uploaded_at = _utc_now()
        doc_dir = _safe_doc_dir(document_id)
        doc_dir.mkdir(parents=True, exist_ok=True)

        matrix = _l2_normalise(np.asarray(vectors, dtype=np.float32))
        np.save(doc_dir / "vectors.npy", matrix)

        chunk_records = [
            {
                "chunk_index": i,
                "text": text,
                "document_id": document_id,
                "filename": filename,
                "uploaded_at": uploaded_at,
                "chunking_strategy": chunking_strategy,
            }
            for i, text in enumerate(chunks)
        ]
        (doc_dir / "chunks.json").write_text(
            json.dumps(chunk_records, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

        entry = {
            "document_id": document_id,
            "filename": filename,
            "chunk_count": len(chunks),
            "uploaded_at": uploaded_at,
            "chunking_strategy": chunking_strategy,
            "vector_dim": int(matrix.shape[1]) if matrix.size else 0,
        }
        catalog = self._load_catalog()
        catalog["documents"].append(entry)
        self._save_catalog(catalog)

        # Refresh cache for the new doc.
        self._cache[document_id] = _DocumentBundle(
            document_id=document_id,
            filename=filename,
            vectors=matrix,
            chunks=chunk_records,
        )
        return entry

    # ----- load / delete ------------------------------------------------------
    def _load_document(self, document_id: str) -> Optional[_DocumentBundle]:
        if document_id in self._cache:
            return self._cache[document_id]
        doc_dir = _safe_doc_dir(document_id)
        vec_path = doc_dir / "vectors.npy"
        chunks_path = doc_dir / "chunks.json"
        if not vec_path.exists() or not chunks_path.exists():
            return None
        try:
            vectors = np.load(vec_path)
            chunks = json.loads(chunks_path.read_text(encoding="utf-8"))
        except Exception as e:  # noqa: BLE001
            logger.warning("Could not load document %s: %s", document_id, e)
            return None
        if vectors.dtype != np.float32:
            vectors = vectors.astype(np.float32, copy=False)
        bundle = _DocumentBundle(
            document_id=document_id,
            filename=chunks[0].get("filename", "") if chunks else "",
            vectors=vectors,
            chunks=chunks,
        )
        self._cache[document_id] = bundle
        return bundle

    def delete_document(self, document_id: str) -> bool:
        catalog = self._load_catalog()
        before = len(catalog.get("documents", []))
        catalog["documents"] = [
            d for d in catalog.get("documents", [])
            if d.get("document_id") != document_id
        ]
        removed = len(catalog["documents"]) < before
        if removed:
            self._save_catalog(catalog)
        # Remove on-disk artifacts (best-effort).
        try:
            doc_dir = _safe_doc_dir(document_id)
            if doc_dir.exists():
                for p in doc_dir.iterdir():
                    p.unlink(missing_ok=True)
                doc_dir.rmdir()
        except Exception as e:  # noqa: BLE001
            logger.warning("Could not delete document files %s: %s", document_id, e)
        self._cache.pop(document_id, None)
        return removed

    # ----- search -------------------------------------------------------------
    def search(self, query_vector: List[float], limit: int) -> List[Dict[str, Any]]:
        if limit <= 0:
            return []
        q = np.asarray(query_vector, dtype=np.float32).reshape(1, -1)
        q = _l2_normalise(q)

        results: List[Dict[str, Any]] = []
        for entry in self.list_documents():
            doc_id = entry.get("document_id")
            if not doc_id:
                continue
            bundle = self._load_document(doc_id)
            if bundle is None or bundle.vectors.size == 0:
                continue
            if bundle.vectors.shape[1] != q.shape[1]:
                logger.warning(
                    "Skipping %s: vector dim %d != query dim %d",
                    doc_id, bundle.vectors.shape[1], q.shape[1],
                )
                continue
            sims = bundle.vectors @ q[0]
            # Take the top per-document then merge globally.
            top_per_doc = min(limit, sims.shape[0])
            best_idx = np.argpartition(-sims, top_per_doc - 1)[:top_per_doc]
            for i in best_idx:
                chunk = bundle.chunks[int(i)]
                results.append({
                    "score": float(sims[int(i)]),
                    "text": chunk.get("text", ""),
                    "filename": chunk.get("filename", ""),
                    "document_id": chunk.get("document_id", ""),
                    "chunk_index": int(chunk.get("chunk_index", i)),
                })

        results.sort(key=lambda r: r["score"], reverse=True)
        return results[:limit]


# ---------------------------------------------------------------------------
# Public RAG service (same API surface as the old QdrantRAGService)
# ---------------------------------------------------------------------------

class RAGService:
    """Embed documents with OpenAI, persist with LocalVectorStore."""

    def __init__(self):
        self.top_k = qdrant_config.TOP_K
        self.store = LocalVectorStore(STORE_DIR)
        self._embeddings = None

    @property
    def enabled(self) -> bool:
        api_key = (llm_config.OPENAI_API_KEY or "").strip()
        return bool(api_key) and api_key not in (
            "your_key",
            "your_openai_api_key_here",
        )

    # Aliases for legacy names so existing imports keep working.
    @property
    def collection(self) -> str:
        return "local_vector_store"

    def _get_embeddings(self):
        if self._embeddings is None:
            from langchain_openai import OpenAIEmbeddings

            self._embeddings = OpenAIEmbeddings(
                model=qdrant_config.EMBEDDING_MODEL,
                openai_api_key=llm_config.OPENAI_API_KEY,
            )
        return self._embeddings

    def _embed(self, texts: List[str]) -> List[List[float]]:
        return self._get_embeddings().embed_documents(texts)

    def _embed_query(self, query: str) -> List[float]:
        return self._get_embeddings().embed_query(query)

    # ----- ingest -------------------------------------------------------------
    def ingest_file(
        self,
        filename: str,
        file_bytes: bytes,
        chunking_strategy: Optional[str] = None,
    ) -> Dict[str, Any]:
        if not self.enabled:
            raise RuntimeError(
                "RAG is not configured. Set OPENAI_API_KEY in backend/.env"
            )

        strategy = normalize_strategy(chunking_strategy or DEFAULT_STRATEGY)
        text = extract_text(filename, file_bytes)
        chunks = chunk_text(
            text,
            chunk_size=qdrant_config.CHUNK_SIZE,
            chunk_overlap=qdrant_config.CHUNK_OVERLAP,
            strategy=strategy,
        )
        if not chunks:
            raise ValueError("No text could be extracted from the document.")

        vectors = self._embed(chunks)
        entry = self.store.add_document(
            filename=filename,
            chunks=chunks,
            vectors=vectors,
            chunking_strategy=strategy,
        )
        logger.info(
            "Ingested %s (%d chunks, strategy=%s) -> %s",
            filename, len(chunks), strategy, entry["document_id"],
        )
        return entry

    # ----- list / delete ------------------------------------------------------
    def list_documents(self) -> List[Dict[str, Any]]:
        return self.store.list_documents()

    def delete_document(self, document_id: str) -> bool:
        return self.store.delete_document(document_id)

    # ----- search -------------------------------------------------------------
    def search(
        self,
        query: str,
        top_k: Optional[int] = None,
        use_reranker: Optional[bool] = None,
    ) -> List[Dict[str, Any]]:
        if not self.enabled or not (query or "").strip():
            return []
        if not self.list_documents():
            return []

        rerank_active = (
            qdrant_config.RERANK_ENABLED if use_reranker is None else bool(use_reranker)
        )
        final_k = top_k or self.top_k
        fetch_k = max(final_k, qdrant_config.RERANK_FETCH_K) if rerank_active else final_k

        query_vector = self._embed_query(query)
        results = self.store.search(query_vector, limit=fetch_k)

        if rerank_active and results:
            try:
                from app.rag_reranker import get_reranker
                results = get_reranker().rerank_chunks(query, results, top_k=final_k)
            except Exception as e:  # noqa: BLE001
                logger.warning("Reranker unavailable, returning raw scores: %s", e)

        return results[:final_k]


_rag_service: Optional[RAGService] = None


def get_rag_service() -> RAGService:
    """Process-wide singleton."""
    global _rag_service
    if _rag_service is None:
        _rag_service = RAGService()
    return _rag_service
