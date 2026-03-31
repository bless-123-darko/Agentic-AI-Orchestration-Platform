import asyncio
import json

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
import redis.asyncio as redis

from core.config import settings

router = APIRouter()


async def redis_subscriber(run_id: str, ws: WebSocket) -> None:
    r = redis.from_url(settings.REDIS_URL, decode_responses=True)
    pubsub = r.pubsub()
    await pubsub.subscribe(f"run:{run_id}")
    try:
        async for message in pubsub.listen():
            if message["type"] == "message":
                await ws.send_text(message["data"])
    except asyncio.CancelledError:
        pass
    finally:
        await pubsub.unsubscribe(f"run:{run_id}")
        await pubsub.close()
        await r.close()


@router.websocket("/runs/{run_id}")
async def websocket_run_stream(websocket: WebSocket, run_id: str) -> None:
    await websocket.accept()
    task = asyncio.create_task(redis_subscriber(run_id, websocket))
    try:
        while True:
            try:
                data = await asyncio.wait_for(websocket.receive_text(), timeout=30.0)
                # Optional: handle client messages (e.g. ping)
                if data == "ping":
                    await websocket.send_text(json.dumps({"type": "pong"}))
            except asyncio.TimeoutError:
                await websocket.send_text(json.dumps({"type": "ping"}))
            except WebSocketDisconnect:
                break
    finally:
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass
