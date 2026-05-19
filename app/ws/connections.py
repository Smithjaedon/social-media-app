import uuid

from fastapi import APIRouter, WebSocket

from app.ws.manager import manager

router = APIRouter()


@router.websocket("/ws/{room_id}")
async def connect_to_room(websocket: WebSocket, room_id: uuid.UUID):
    await manager.connect(websocket, room_id)
    try:
        while True:
            data = await websocket.receive_text()
            await manager.broadcast(data, room_id, excludes=websocket)
    except Exception as e:
        print(f"WebSocket error: {e}")
    finally:
        manager.disconnect(websocket, room_id)
