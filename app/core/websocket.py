import asyncio
import logging

from fastapi import WebSocket


logger = logging.getLogger(__name__)


class ConnectionManager:
    def __init__(self):
        self.active_connections: list[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

        logger.info(
            "WebSocket connected | active_connections=%s",
            len(self.active_connections),
        )

    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)

            logger.info(
                "WebSocket disconnected | active_connections=%s",
                len(self.active_connections),
            )

    async def broadcast(self, message: dict):
        disconnected_connections = []

        for connection in self.active_connections:
            try:
                await connection.send_json(message)

            except Exception:
                disconnected_connections.append(connection)

        for connection in disconnected_connections:
            self.disconnect(connection)

    def broadcast_sync(self, message: dict):
        try:
            loop = asyncio.get_running_loop()
            loop.create_task(self.broadcast(message))

        except RuntimeError:
            asyncio.run(self.broadcast(message))


manager = ConnectionManager()