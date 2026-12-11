"""
WebSocket service — manages WebSocket connections and bridges
Redis Pub/Sub messages to connected clients for real-time progress updates.
"""
import json
import logging
import asyncio
from typing import Dict, Set
from fastapi import WebSocket
import redis.asyncio as aioredis

from app.core.config import settings

logger = logging.getLogger("websocket_service")


class WebSocketManager:
    """
    Manages WebSocket connections and subscribes to Redis Pub/Sub
    channels for real-time task progress delivery.
    """

    def __init__(self):
        self.active_connections: Dict[str, Set[WebSocket]] = {}
        self.redis: aioredis.Redis = None

    async def get_redis(self) -> aioredis.Redis:
        if self.redis is None:
            self.redis = aioredis.from_url(
                settings.REDIS_URL,
                decode_responses=True
            )
        return self.redis

    async def connect(self, websocket: WebSocket, task_id: str):
        """Accept a WebSocket connection and register it for a task."""
        await websocket.accept()
        if task_id not in self.active_connections:
            self.active_connections[task_id] = set()
        self.active_connections[task_id].add(websocket)
        logger.info(f"WebSocket connected for task {task_id}")

    def disconnect(self, websocket: WebSocket, task_id: str):
        """Remove a WebSocket connection."""
        if task_id in self.active_connections:
            self.active_connections[task_id].discard(websocket)
            if not self.active_connections[task_id]:
                del self.active_connections[task_id]
        logger.info(f"WebSocket disconnected for task {task_id}")

    async def broadcast_to_task(self, task_id: str, message: dict):
        """Send a message to all WebSocket connections for a task."""
        if task_id in self.active_connections:
            disconnected = set()
            for ws in self.active_connections[task_id]:
                try:
                    await ws.send_json(message)
                except Exception:
                    disconnected.add(ws)
            for ws in disconnected:
                self.active_connections[task_id].discard(ws)

    async def subscribe_and_forward(self, websocket: WebSocket, task_id: str):
        """
        Subscribe to Redis Pub/Sub channel for this task and forward
        messages to the WebSocket client. This runs until the task
        completes or the WebSocket disconnects.
        """
        r = await self.get_redis()
        pubsub = r.pubsub()
        channel = f"task_progress:{task_id}"

        try:
            await pubsub.subscribe(channel)
            logger.info(f"Subscribed to Redis channel: {channel}")

            while True:
                message = await pubsub.get_message(
                    ignore_subscribe_messages=True,
                    timeout=1.0
                )
                if message and message["type"] == "message":
                    data = json.loads(message["data"])
                    await websocket.send_json(data)

                    # Check if task is completed or failed
                    status = data.get("status", "")
                    if status in ("completed", "failed"):
                        logger.info(f"Task {task_id} {status}, closing WS subscription")
                        break

                await asyncio.sleep(0.1)

        except Exception as e:
            logger.error(f"WebSocket/Redis error for task {task_id}: {e}")
        finally:
            await pubsub.unsubscribe(channel)
            await pubsub.close()


def publish_progress(task_id: str, project_id: str, status: str,
                     progress: int, message: str, stage: str = "",
                     data: dict = None):
    """
    Publish a progress update to Redis Pub/Sub.
    Called from Celery worker (synchronous context).
    """
    import redis as sync_redis

    try:
        r = sync_redis.from_url(settings.REDIS_URL)
        payload = json.dumps({
            "task_id": task_id,
            "project_id": project_id,
            "status": status,
            "progress": progress,
            "message": message,
            "stage": stage,
            "data": data or {}
        })
        r.publish(f"task_progress:{task_id}", payload)
        r.close()
    except Exception as e:
        logger.error(f"Failed to publish progress: {e}")


# Singleton manager
ws_manager = WebSocketManager()
