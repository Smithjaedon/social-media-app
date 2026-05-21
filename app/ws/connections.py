import json
import uuid

from fastapi import APIRouter, WebSocket

from app.models import Message, Room, User
from app.ws.manager import manager

router = APIRouter()


@router.websocket("/ws/{room_id}/{client_id}")
async def connect_to_room(
    websocket: WebSocket, room_id: uuid.UUID, client_id: uuid.UUID
):
    await manager.connect(websocket, room_id)

    user = await User.get_or_none(id=client_id)
    if not user:
        await websocket.close(code=1008, reason="Unknown user")
        manager.disconnect(websocket, room_id)
        return

    room = await Room.get_or_none(id=room_id).prefetch_related("members", "messages")
    if not room:
        await websocket.close(code=1008, reason="Unknown room")
        manager.disconnect(websocket, room_id)
        return

    if user not in room.members:
        await room.members.add(user)
    try:
        while True:
            data = await websocket.receive_text()
            if json.loads(data).get("type") == "message":
                await Message.create(content=data, sender_id=client_id, room_id=room_id)
            await manager.broadcast(data, room_id, excludes=websocket)
    except Exception as e:
        print(f"WebSocket error: {e}")
    finally:
        manager.disconnect(websocket, room_id)
