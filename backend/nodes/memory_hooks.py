"""
LangGraph Node: Memory Hooks
Session memory via Redis Agent Memory; legacy in-memory stubs retained for compatibility.
"""
import asyncio
import uuid
from typing import Dict, List, Any, Optional
import logging
from datetime import datetime

from app.redis_memory import get_redis_memory_client

logger = logging.getLogger(__name__)

# In-memory storage for development (replace with vector DB in production)
_MEMORY_STORE: List[Dict[str, Any]] = []
_SESSION_MEMORY: Dict[str, List[Dict[str, Any]]] = {}

# Memory management constants
MAX_MEMORY_ITEMS = 1000
MAX_SESSION_ITEMS = 100


def _run_async(coro):
    """Run async coroutine from sync LangGraph nodes (workflow runs in a worker thread)."""
    try:
        return asyncio.run(coro)
    except RuntimeError:
        loop = asyncio.new_event_loop()
        try:
            return loop.run_until_complete(coro)
        finally:
            loop.close()


async def load_session_memory(session_id: str, max_turns: int = 20) -> List[Dict]:
    """
    Fetch conversation history for a session from Redis Agent Memory.
    Returns OpenAI-compatible messages list: [{"role": "user"|"assistant", "content": "..."}]
    """
    client = get_redis_memory_client()
    return await client.get_session_history(session_id, max_turns=max_turns)


async def save_message_to_memory(session_id: str, role: str, content: str) -> None:
    """
    Persist a single message turn to Redis Agent Memory.
    role: "user" or "assistant"
    """
    if not session_id or not content:
        return
    client = get_redis_memory_client()
    await client.add_event(session_id=session_id, role=role, content=content)


def _format_conversation_context(conversation_history: List[Dict]) -> str:
    """Format Redis history as plain text for prompt context."""
    parts = []
    for turn in conversation_history:
        role = turn.get("role", "")
        content = turn.get("content", "")
        if not content:
            continue
        if role == "user":
            parts.append(f"User: {content}")
        elif role == "assistant":
            parts.append(f"Assistant: {content}")
    return "\n".join(parts)


def _enrich_history_from_session_store(
    session_id: str,
    conversation_history: List[Dict],
) -> List[Dict]:
    """
    Backfill [SQL:] / [Data columns:] on assistant turns when Redis only has plain reply text.
    Uses in-memory SESSION_STORE messages written by main.py on each chat response.
    """
    if not session_id or not conversation_history:
        return conversation_history

    try:
        from app.main import SESSION_STORE
    except ImportError:
        return conversation_history

    store_msgs = SESSION_STORE.get(session_id) or []
    bot_entries = [
        m for m in store_msgs
        if m.get("bot") and (m.get("sql") or m.get("results"))
    ]
    if not bot_entries:
        return conversation_history

    try:
        from app.redis_memory import format_assistant_memory_content
    except ImportError:
        return conversation_history

    bot_idx = 0
    enriched: List[Dict] = []
    for turn in conversation_history:
        if turn.get("role") != "assistant":
            enriched.append(turn)
            continue
        content = turn.get("content", "") or ""
        if "[SQL:" in content:
            enriched.append(turn)
            continue
        if bot_idx < len(bot_entries):
            msg = bot_entries[bot_idx]
            bot_idx += 1
            content = format_assistant_memory_content(
                msg.get("bot") or content,
                sql=msg.get("sql"),
                results=msg.get("results"),
            )
        enriched.append({**turn, "content": content})
    return enriched


def upsert_embedding(session_id: str, text: str, metadata: Optional[Dict[str, Any]] = None) -> str:
    """
    Upsert text embedding to vector database (stub implementation).
    """
    try:
        embedding_id = str(uuid.uuid4())

        memory_item = {
            "id": embedding_id,
            "session_id": session_id,
            "text": text,
            "metadata": metadata or {},
            "timestamp": datetime.now().isoformat(),
        }

        _MEMORY_STORE.append(memory_item)

        if len(_MEMORY_STORE) > MAX_MEMORY_ITEMS:
            _MEMORY_STORE[:] = _MEMORY_STORE[-MAX_MEMORY_ITEMS:]

        if session_id not in _SESSION_MEMORY:
            _SESSION_MEMORY[session_id] = []
        _SESSION_MEMORY[session_id].append(memory_item)

        if len(_SESSION_MEMORY[session_id]) > MAX_SESSION_ITEMS:
            _SESSION_MEMORY[session_id] = _SESSION_MEMORY[session_id][-MAX_SESSION_ITEMS:]

        return embedding_id

    except Exception as e:
        logger.error(f"Error upserting embedding: {e}")
        return ""


def retrieve_similar(text: str, k: int = 5) -> List[Dict[str, Any]]:
    """Retrieve similar memories from vector database (stub implementation)."""
    try:
        if not _MEMORY_STORE:
            return []

        query_words = (text or "").lower().split()
        similar_items = []

        for item in _MEMORY_STORE:
            item_text = item["text"].lower()
            matches = sum(1 for word in query_words if word in item_text)
            if matches > 0:
                similar_items.append({
                    **item,
                    "similarity_score": matches / len(query_words),
                })

        similar_items.sort(key=lambda x: x["similarity_score"], reverse=True)
        return similar_items[:k]

    except Exception as e:
        logger.error(f"Error retrieving similar memories: {e}")
        return []


def get_session_messages(session_id: str, limit: int = 10) -> List[Dict[str, Any]]:
    """Get recent messages for a session from in-memory stub."""
    try:
        if session_id not in _SESSION_MEMORY:
            return []
        return _SESSION_MEMORY[session_id][-limit:]
    except Exception as e:
        logger.error(f"Error getting session messages: {e}")
        return []


def get_conversation_context(session_id: str, limit: int = 5) -> str:
    """
    Get formatted conversation context for the LLM.
    Prefers Redis Agent Memory; falls back to in-memory SESSION_STORE.
    """
    try:
        max_turns = max(limit * 2, 10)
        conversation_history = _run_async(load_session_memory(session_id, max_turns=max_turns))
        if conversation_history:
            return _format_conversation_context(conversation_history[-max_turns:])

        try:
            from app.main import SESSION_STORE
        except ImportError as e:
            logger.warning(f"Could not import SESSION_STORE: {e}")
            return ""

        if session_id not in SESSION_STORE:
            return ""

        messages = SESSION_STORE[session_id][-limit * 2:]
        context_parts = []

        for message in messages:
            if message.get("user"):
                context_parts.append(f"User: {message['user']}")
            elif message.get("bot"):
                bot_text = message["bot"]
                if message.get("sql"):
                    bot_text += f" [SQL: {message['sql']}]"
                if message.get("results") and len(message.get("results", [])) > 0:
                    first_result = message["results"][0]
                    columns = list(first_result.keys()) if first_result else []
                    bot_text += f" [Data columns: {', '.join(columns)}]"
                context_parts.append(f"Assistant: {bot_text}")

        return "\n".join(context_parts)

    except Exception as e:
        logger.error(f"Error getting conversation context: {e}")
        return ""


def memory_retrieval_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    LangGraph node function for memory retrieval.
    Loads Redis session history and injects it into workflow state.
    """
    user_text = state.get("user_text", "")
    session_id = state.get("session_id", "")

    conversation_history: List[Dict] = []
    if session_id:
        conversation_history = _run_async(load_session_memory(session_id, max_turns=20))
        conversation_history = _enrich_history_from_session_store(
            session_id, conversation_history
        )

    conversation_context = _format_conversation_context(conversation_history)

    # Redis history is injected as structured messages in llm_nodes; avoid duplicating
    # the full transcript in retrieved_memory or stub vector "Previous/Recent" lines.
    if not conversation_context and session_id:
        conversation_context = get_conversation_context(session_id, limit=3)

    return {
        **state,
        "conversation_history": conversation_history,
        "retrieved_memory": [],
        "long_term_memories": [],
        "short_term_memories": [],
        "conversation_context": conversation_context,
    }


def memory_upsert_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    LangGraph node function for memory upsert (legacy stub embeddings).
    Redis persistence is handled in main.py after the workflow completes.
    """
    session_id = state.get("session_id", "")
    user_text = state.get("user_text", "")
    reply = state.get("reply", "")

    try:
        if user_text:
            upsert_embedding(session_id, user_text, {"type": "user", "session_id": session_id})

        if reply:
            upsert_embedding(session_id, reply, {"type": "bot", "session_id": session_id})

        return {
            **state,
            "memory_upsert_success": True,
        }

    except Exception as e:
        logger.error(f"Error upserting memory: {e}")
        return {
            **state,
            "memory_upsert_success": False,
            "memory_upsert_error": str(e),
        }
