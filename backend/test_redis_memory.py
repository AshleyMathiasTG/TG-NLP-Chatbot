"""Quick integration test for Redis Agent Memory (uses backend/.env)."""
import asyncio
import uuid
from dotenv import load_dotenv

load_dotenv()

from app.redis_memory import get_redis_memory_client, save_conversation_turn
from app.config import get_config


async def main():
    cfg = get_config()
    client = get_redis_memory_client()

    print("=== Redis Agent Memory test ===")
    print(f"Host configured: {bool(cfg.REDIS_AGENT_MEMORY_HOST)}")
    print(f"Store ID configured: {bool(cfg.REDIS_AGENT_MEMORY_STORE_ID)}")
    print(f"API key configured: {bool(cfg.REDIS_AGENT_MEMORY_API_KEY)}")
    print(f"Client enabled: {client.enabled}")

    if not client.enabled:
        print("FAIL: Client not enabled — check REDIS_* env vars in .env")
        return 1

    session_id = f"test-{uuid.uuid4()}"
    print(f"Test session: {session_id}")

    await save_conversation_turn(
        session_id,
        "How many employees are there?",
        "There are 42 employees in the database.",
    )
    print("save_conversation_turn: OK")

    history = await client.get_session_history(session_id, max_turns=20)
    print(f"get_session_history: {len(history)} message(s)")
    for i, turn in enumerate(history, 1):
        preview = (turn.get("content") or "")[:60]
        print(f"  {i}. [{turn.get('role')}] {preview}...")

    order_ok = (
        len(history) >= 2
        and history[0].get("role") == "user"
        and history[1].get("role") == "assistant"
    )
    print(f"message order (user then assistant): {'OK' if order_ok else 'FAIL'}")

    ok_del = await client.delete_session(session_id)
    print(f"delete_session: {'OK' if ok_del else 'FAIL'}")

    if order_ok and len(history) >= 2 and ok_del:
        print("\nRESULT: All Redis memory operations succeeded.")
        return 0

    print("\nRESULT: One or more operations failed — check backend logs for details.")
    return 1


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
