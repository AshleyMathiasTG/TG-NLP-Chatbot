"""
Redis Agent Memory client — wraps the Redis Cloud Agent Memory REST API
for session-scoped conversation persistence.
"""
import httpx
import logging
from datetime import datetime, timezone
from typing import List, Dict, Optional

from .config import get_config

logger = logging.getLogger(__name__)


class RedisAgentMemoryClient:
    """
    Async HTTP client for Redis Agent Memory REST API.
    All methods are async and use httpx.AsyncClient.
    Errors are caught and logged — never raise to callers,
    so a Redis outage does NOT break the chat flow.
    """

    def __init__(self):
        config = get_config()
        self.host = (config.REDIS_AGENT_MEMORY_HOST or "").rstrip("/")
        self.api_key = config.REDIS_AGENT_MEMORY_API_KEY or ""
        self.store_id = config.REDIS_AGENT_MEMORY_STORE_ID or ""
        self.headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "accept": "application/json",
        }
        self.enabled = bool(self.host and self.api_key and self.store_id)
        if not self.enabled:
            logger.warning("Redis Agent Memory not configured — running without persistent memory.")

    async def add_event(
        self,
        session_id: str,
        role: str,
        content: str,
        metadata: Optional[Dict] = None,
    ) -> bool:
        """Store a single message turn (user or assistant) in Redis session memory."""
        if not self.enabled:
            return False
        if not session_id or not content:
            return False

        role_normalized = (role or "").lower()
        if role_normalized not in ("user", "assistant"):
            logger.warning(f"[RedisMemory] Invalid role '{role}', skipping event")
            return False

        api_role = "USER" if role_normalized == "user" else "ASSISTANT"
        url = f"{self.host}/v1/stores/{self.store_id}/session-memory/events"
        payload = {
            "sessionId": session_id,
            "actorId": role_normalized,
            "role": api_role,
            "content": [{"text": content}],
            "createdAt": datetime.now(timezone.utc).isoformat(),
            "metadata": metadata or {"source": "nl-sql-chatbot"},
        }
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                resp = await client.post(url, json=payload, headers=self.headers)
                resp.raise_for_status()
                return True
        except Exception as e:
            logger.error(f"[RedisMemory] Failed to add event for session {session_id}: {e}")
            return False

    async def get_session_history(
        self,
        session_id: str,
        max_turns: int = 20,
    ) -> List[Dict]:
        """
        Fetch conversation history for a session.
        Returns a list of dicts: [{"role": "user"|"assistant", "content": "..."}]
        Ready to be injected into OpenAI messages format.
        Returns [] on error.
        """
        if not self.enabled:
            return []
        if not session_id:
            return []

        url = f"{self.host}/v1/stores/{self.store_id}/session-memory/{session_id}"
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                resp = await client.get(url, headers=self.headers)
                resp.raise_for_status()
                data = resp.json()
                events = data.get("events", [])

                def _event_sort_key(event: Dict) -> str:
                    return event.get("systemTimestamp") or event.get("createdAt") or ""

                events = sorted(events, key=_event_sort_key)
                events = events[-max_turns:]

                history = []
                for event in events:
                    raw_role = (event.get("role") or "").lower()
                    if raw_role == "user":
                        role = "user"
                    elif raw_role in ("assistant", "ai"):
                        role = "assistant"
                    else:
                        continue
                    texts = event.get("content", [])
                    text = " ".join(
                        c.get("text", "") for c in texts if isinstance(c, dict) and c.get("text")
                    ).strip()
                    if text:
                        history.append({"role": role, "content": text})
                return history
        except Exception as e:
            logger.error(f"[RedisMemory] Failed to get history for session {session_id}: {e}")
            return []

    async def delete_session(self, session_id: str) -> bool:
        """Delete all session memory for a given session (called on session delete)."""
        if not self.enabled:
            return False
        if not session_id:
            return False

        url = f"{self.host}/v1/stores/{self.store_id}/session-memory/{session_id}"
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                resp = await client.delete(url, headers=self.headers)
                resp.raise_for_status()
                logger.info(f"[RedisMemory] Deleted session {session_id}")
                return True
        except Exception as e:
            logger.error(f"[RedisMemory] Failed to delete session {session_id}: {e}")
            return False


_redis_memory_client: Optional[RedisAgentMemoryClient] = None


def get_redis_memory_client() -> RedisAgentMemoryClient:
    global _redis_memory_client
    if _redis_memory_client is None:
        _redis_memory_client = RedisAgentMemoryClient()
    return _redis_memory_client


def format_assistant_memory_content(
    reply: str,
    sql: Optional[str] = None,
    results: Optional[list] = None,
) -> str:
    """
    Build assistant turn text for Redis/history so follow-ups can recover SQL and columns.
    Chart and contextual queries parse [SQL: ...] and [Data columns: ...] from this string.
    """
    text = (reply or "").strip()
    if sql and str(sql).strip():
        text += f" [SQL: {str(sql).strip()}]"
    if results and len(results) > 0 and isinstance(results[0], dict):
        columns = list(results[0].keys())
        if columns:
            text += f" [Data columns: {', '.join(str(c) for c in columns)}]"
        text += f" [Row count: {len(results)}]"
    return text


async def save_conversation_turn(
    session_id: str,
    user_content: str,
    assistant_content: str,
    sql: Optional[str] = None,
    results: Optional[list] = None,
) -> None:
    """
    Persist one chat turn to Redis in conversational order (user, then assistant).
    Used after the HTTP response path so ordering stays correct under load.
    """
    if not session_id:
        return
    client = get_redis_memory_client()
    if not client.enabled:
        return
    if user_content:
        await client.add_event(session_id, "user", user_content)
    if assistant_content:
        enriched = format_assistant_memory_content(assistant_content, sql=sql, results=results)
        await client.add_event(session_id, "assistant", enriched)
