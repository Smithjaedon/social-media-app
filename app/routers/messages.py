from fastapi import APIRouter, HTTPException
from fastapi_pagination import Page, paginate

from app.auth import TokenDep
from app.models import Message, Room
from app.schemas import MessageCreate, MessageRead

router = APIRouter()


@router.get("/messages", response_model=Page[MessageRead])
async def get_messages(token: TokenDep):
    return paginate(await Message.all())


@router.post("/messages", response_model=MessageRead)
async def create_message(payload: MessageCreate, token: TokenDep):
    room = await Room.get_or_none(id=payload.room_id)
    if not room:
        raise HTTPException(status_code=404, detail="Room not found")
    message = await Message.create(content=payload.content, sender=token, room=room)
    await message.fetch_related("sender", "room")
    return message
