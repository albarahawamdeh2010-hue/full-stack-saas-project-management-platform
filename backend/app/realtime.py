from collections import defaultdict
from fastapi import WebSocket

class ConnectionManager:
    def __init__(self):
        self.connections: dict[int, set[WebSocket]] = defaultdict(set)

    async def connect(self, project_id: int, websocket: WebSocket):
        await websocket.accept()
        self.connections[project_id].add(websocket)

    def disconnect(self, project_id: int, websocket: WebSocket):
        self.connections[project_id].discard(websocket)

    async def broadcast(self, project_id: int, payload: dict):
        stale = []
        for socket in list(self.connections[project_id]):
            try:
                await socket.send_json(payload)
            except Exception:
                stale.append(socket)
        for socket in stale:
            self.disconnect(project_id, socket)

manager = ConnectionManager()
