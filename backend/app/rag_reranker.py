"""
Cross-encoder reranking for RAG using bge-reranker-v2-m3 (quantized ONNX + onnxruntime).

Same inference stack as FlashRank (onnxruntime + tokenizers) but loads the BGE v2-m3
ONNX export because FlashRank's bundled model catalog does not include this checkpoint.
"""
import logging
import os
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

from app.config import qdrant_config

logger = logging.getLogger(__name__)

HF_MODEL_ID = "newtechstudio/bge-reranker-v2-m3-onnx"
DEFAULT_MODEL_DIR = (
    Path(__file__).resolve().parent.parent / "data" / "reranker_models" / "bge-reranker-v2-m3-onnx"
)


def _sigmoid(x: np.ndarray) -> np.ndarray:
    return 1.0 / (1.0 + np.exp(-x))


class BgeRerankerV2M3ONNX:
    """Lazy-loaded bge-reranker-v2-m3 ONNX session tuned for multi-core CPU."""

    def __init__(self):
        self.model_dir = Path(
            os.getenv("RAG_RERANK_MODEL_DIR", str(DEFAULT_MODEL_DIR))
        )
        self.max_length = qdrant_config.RERANK_MAX_LENGTH
        self._session = None
        self._tokenizer = None
        self._load_error: Optional[str] = None

    @property
    def enabled(self) -> bool:
        if not qdrant_config.RERANK_ENABLED:
            return False
        return self._load_error is None or self._session is not None

    @property
    def model_label(self) -> str:
        return "bge-reranker-v2-m3 (ONNX)"

    def _ensure_model_files(self) -> Path:
        onnx_file = self.model_dir / "onnx" / "model.onnx"
        onnx_data = self.model_dir / "onnx" / "model.onnx_data"
        tokenizer_file = self.model_dir / "tokenizer.json"
        if onnx_file.exists() and onnx_data.exists() and tokenizer_file.exists():
            return onnx_file

        try:
            from huggingface_hub import snapshot_download

            logger.info("Downloading %s ONNX weights (first run may take a few minutes)...", HF_MODEL_ID)
            self.model_dir.mkdir(parents=True, exist_ok=True)
            snapshot_download(
                repo_id=HF_MODEL_ID,
                local_dir=str(self.model_dir),
            )
        except Exception as e:
            raise RuntimeError(f"Could not download reranker model: {e}") from e

        if not onnx_file.exists():
            raise RuntimeError(f"ONNX model missing after download: {onnx_file}")
        return onnx_file

    def _lazy_init(self) -> None:
        if self._session is not None:
            return
        if self._load_error:
            raise RuntimeError(self._load_error)

        try:
            import onnxruntime as ort
            from tokenizers import Tokenizer

            onnx_path = self._ensure_model_files()
            threads = qdrant_config.RERANK_THREADS
            if threads <= 0:
                threads = os.cpu_count() or 4

            opts = ort.SessionOptions()
            opts.intra_op_num_threads = threads
            opts.inter_op_num_threads = 1
            opts.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL

            self._session = ort.InferenceSession(
                str(onnx_path),
                sess_options=opts,
                providers=["CPUExecutionProvider"],
            )
            self._tokenizer = Tokenizer.from_file(str(self.model_dir / "tokenizer.json"))
            logger.info(
                "Reranker ready: %s (max_length=%s, cpu_threads=%s)",
                self.model_label,
                self.max_length,
                threads,
            )
        except Exception as e:
            self._load_error = str(e)
            logger.error("Reranker init failed: %s", e)
            raise

    def _score_pairs(self, pairs: List[Tuple[str, str]]) -> List[float]:
        self._lazy_init()
        if not pairs:
            return []

        encodings = [
            self._tokenizer.encode(query, passage) for query, passage in pairs
        ]
        max_len = min(
            self.max_length,
            max((len(enc.ids) for enc in encodings), default=0),
        )
        max_len = max(max_len, 1)
        batch = len(encodings)

        input_ids = np.zeros((batch, max_len), dtype=np.int64)
        attention_mask = np.zeros((batch, max_len), dtype=np.int64)

        for row, enc in enumerate(encodings):
            ids = enc.ids[:max_len]
            length = len(ids)
            input_ids[row, :length] = ids
            attention_mask[row, :length] = 1

        logits = self._session.run(
            None,
            {
                "input_ids": input_ids,
                "attention_mask": attention_mask,
            },
        )[0]
        scores = _sigmoid(np.asarray(logits, dtype=np.float32).reshape(-1))
        return scores.tolist()

    def rerank_chunks(
        self,
        query: str,
        chunks: List[Dict[str, Any]],
        top_k: int,
    ) -> List[Dict[str, Any]]:
        """
        Re-score Qdrant hits with the cross-encoder and return the top_k passages.
        Replaces chunk['score'] with the reranker score (not shown separately in UI).
        """
        if not chunks:
            return []

        if not qdrant_config.RERANK_ENABLED:
            return chunks[:top_k]

        try:
            pairs = [(query, c.get("text") or "") for c in chunks]
            rerank_scores = self._score_pairs(pairs)

            reranked = []
            for chunk, rerank_score in zip(chunks, rerank_scores):
                item = dict(chunk)
                item["score"] = float(rerank_score)
                reranked.append(item)

            reranked.sort(key=lambda x: x["score"], reverse=True)
            return reranked[:top_k]
        except Exception as e:
            logger.warning("Reranking failed, using vector scores only: %s", e)
            return chunks[:top_k]


_reranker: Optional[BgeRerankerV2M3ONNX] = None


def get_reranker() -> BgeRerankerV2M3ONNX:
    global _reranker
    if _reranker is None:
        _reranker = BgeRerankerV2M3ONNX()
    return _reranker


def is_reranking_active() -> bool:
    """Whether reranking is configured (model may load on first query)."""
    return bool(qdrant_config.RERANK_ENABLED)
