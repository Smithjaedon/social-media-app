import uuid

from fastapi import APIRouter, HTTPException
from fastapi_pagination import Page  # , paginate
from fastapi_pagination.ext.tortoise import apaginate

from app.auth import TokenDep
from app.models import Message, Room
from app.schemas import MessageCreate, MessageRead

router = APIRouter()


@router.get("/messages", response_model=Page[MessageRead])
async def get_messages(token: TokenDep):
    return await apaginate(Message.all())


@router.post("/messages", response_model=MessageRead)
async def create_message(payload: MessageCreate, token: TokenDep):
    room = await Room.get_or_none(id=payload.room_id)
    if not room:
        raise HTTPException(status_code=404, detail="Room not found")
    message = await Message.create(content=payload.content, sender=token, room=room)
    await message.fetch_related("sender", "room")
    return message


@router.get("/messages/{room_id}", response_model=Page[MessageRead])
async def get_messages_by_room(room_id: uuid.UUID, token: TokenDep):
    messages = Message.filter(room_id=room_id).prefetch_related(
        "sender", "room", "room__members"
    )
    return await apaginate(messages)
