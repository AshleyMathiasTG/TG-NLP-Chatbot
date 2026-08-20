"""
Backwards-compatibility shim.

The RAG layer used to be backed by Qdrant's local mode. That backend was
removed because the pinned ``qdrant-client`` could not load storage files
produced by newer Qdrant versions (Pydantic ``extra_forbidden`` errors on
``strict_mode_config`` / ``metadata``).

The current implementation lives in ``app.rag_service`` and uses a small,
self-contained NumPy-backed local vector store. This module simply re-exports
the public surface so existing imports keep working unchanged.

For new code, import from ``app.rag_service`` directly.
"""
from app.rag_service import (  # noqa: F401
    RAGService,
    LocalVectorStore,
    STORE_DIR,
    CATALOG_PATH,
    get_rag_service,
)

# Legacy class alias (some callers reference the old name).
QdrantRAGService = RAGService
