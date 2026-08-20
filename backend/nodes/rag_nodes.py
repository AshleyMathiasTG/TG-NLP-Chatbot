"""
LangGraph nodes for document RAG workflow (local vector store).
"""
import logging
from typing import Any, Dict, List

from app.config import llm_config
from app.qdrant_rag import get_rag_service

logger = logging.getLogger(__name__)


def _dedupe_sources_for_display(chunks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """One row per document; keep best score and how many chunks were retrieved."""
    by_doc: Dict[str, Dict[str, Any]] = {}
    for chunk in chunks:
        doc_id = chunk.get("document_id") or chunk.get("filename") or "unknown"
        score = float(chunk.get("score") or 0)
        if doc_id not in by_doc:
            by_doc[doc_id] = {
                "filename": chunk.get("filename", ""),
                "document_id": chunk.get("document_id", ""),
                "score": score,
                "passage_count": 1,
            }
        else:
            entry = by_doc[doc_id]
            entry["passage_count"] += 1
            if score > entry["score"]:
                entry["score"] = score
    return sorted(by_doc.values(), key=lambda x: x["score"], reverse=True)


RAG_SYSTEM_PROMPT = """You are a document assistant for TG Data Chatbot.
Answer the user's question using ONLY the provided document excerpts.
If the excerpts do not contain enough information, say so clearly and suggest uploading a more relevant document.
Do not invent facts not supported by the excerpts.
When you use information from a source, be specific and concise.
SQL and database tables are NOT available in this mode — only the uploaded documents."""


def rag_retrieval_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """Retrieve relevant chunks from the local vector store for the user question."""
    user_text = state.get("user_text", "")
    use_reranker = state.get("use_reranker")  # None / True / False
    rag_chunks: List[Dict[str, Any]] = []
    rag_context = ""

    try:
        service = get_rag_service()
        if not service.enabled:
            return {
                **state,
                "rag_chunks": [],
                "rag_context": "",
                "rag_error": "RAG not configured (OPENAI_API_KEY required)",
            }

        rag_chunks = service.search(user_text, use_reranker=use_reranker)
        if not rag_chunks:
            docs = service.list_documents()
            if not docs:
                rag_context = "No documents have been uploaded yet."
            else:
                rag_context = "No relevant passages found in uploaded documents."
        else:
            parts = []
            for i, hit in enumerate(rag_chunks, 1):
                parts.append(
                    f"[Source {i}: {hit.get('filename', 'document')} | score={hit.get('score', 0):.3f}]\n"
                    f"{hit.get('text', '')}"
                )
            rag_context = "\n\n".join(parts)

        return {
            **state,
            "rag_chunks": rag_chunks,
            "rag_context": rag_context,
            "rag_error": None,
        }
    except Exception as e:
        logger.error("RAG retrieval failed: %s", e)
        return {
            **state,
            "rag_chunks": [],
            "rag_context": "",
            "rag_error": str(e),
        }


def rag_answer_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """Generate an answer from retrieved document chunks."""
    user_text = state.get("user_text", "")
    rag_context = state.get("rag_context", "")
    rag_chunks = state.get("rag_chunks", [])
    preferred_language = state.get("preferred_language")
    conversation_history = state.get("conversation_history", [])

    if state.get("rag_error"):
        return {
            **state,
            "reply": (
                "Document search is unavailable. "
                f"({state.get('rag_error')})."
            ),
            "answer_source": "rag",
            "sql": "",
            "error": state.get("rag_error"),
        }

    if not rag_chunks:
        reply = (
            "I could not find relevant content in your uploaded documents for this question. "
            "Try rephrasing or upload a document that contains this information."
        )
        if rag_context == "No documents have been uploaded yet.":
            reply = (
                "No documents are uploaded yet. Use the sidebar to upload a PDF or DOCX file, "
                "then ask your question again with **Answer from documents** enabled."
            )
        return {
            **state,
            "reply": reply,
            "answer_source": "rag",
            "rag_sources": [],
            "sql": "",
            "error": None,
        }

    lang_note = ""
    if preferred_language == "ar":
        lang_note = "\nRespond in Arabic."
    elif preferred_language == "en":
        lang_note = "\nRespond in English."

    try:
        if not llm_config.OPENAI_API_KEY:
            return {
                **state,
                "reply": "LLM is not configured. Cannot generate document-based answers.",
                "answer_source": "rag",
                "sql": "",
                "error": "OpenAI API key missing",
            }

        from app.llm_clients import generate_rag_answer

        result = generate_rag_answer(
            user_text=user_text,
            rag_context=rag_context,
            system_prompt=RAG_SYSTEM_PROMPT,
            conversation_history=conversation_history,
            language_note=lang_note,
        )
        reply = (result.text or "").strip()
        rag_sources = _dedupe_sources_for_display(rag_chunks)

        logger.info("rag_answer via %s", result.model_used)

        return {
            **state,
            "reply": reply,
            "answer_source": "rag",
            "rag_sources": rag_sources,
            "sql": "",
            "chart_data": None,
            "chart_base64": None,
            "chart_title": None,
            "error": result.error,
            "result_llm_success": bool(reply),
        }
    except Exception as e:
        logger.error("RAG answer generation failed: %s", e)
        return {
            **state,
            "reply": "Sorry, I could not generate an answer from your documents. Please try again.",
            "answer_source": "rag",
            "sql": "",
            "error": str(e),
            "result_llm_success": False,
        }
