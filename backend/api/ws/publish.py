"""Publish run events to Redis for WebSocket fanout."""

import json
from typing import Any

import redis.asyncio as redis
from core.config import settings

_redis: redis.Redis | None = None


def get_redis_sync() -> redis.Redis:
    """Sync Redis for use in Celery worker (no async)."""
    import redis as redis_sync
    return redis_sync.from_url(settings.REDIS_URL, decode_responses=True)


async def get_redis() -> redis.Redis:
    global _redis
    if _redis is None:
        _redis = redis.from_url(settings.REDIS_URL, decode_responses=True)
    return _redis


def publish_run_event_sync(run_id: str, event: dict[str, Any]) -> None:
    """Call from Celery worker (sync)."""
    r = get_redis_sync()
    r.publish(f"run:{run_id}", json.dumps(event))


async def publish_run_event(run_id: str, event: dict[str, Any]) -> None:
    r = await get_redis()
    await r.publish(f"run:{run_id}", json.dumps(event))
