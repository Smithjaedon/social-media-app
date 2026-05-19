import uuid

from fastapi import APIRouter, HTTPException
from fastapi_pagination import Page, paginate

from app.auth import TokenDep
from app.models import Room, User
from app.schemas import RoomRead

router = APIRouter()


@router.get("/rooms", response_model=Page[RoomRead])
async def get_rooms(token: TokenDep):
    return paginate(await Room.all())


@router.post("/rooms/{user_id}", response_model=RoomRead)
async def create_room(user_id: uuid.UUID, token: TokenDep):
    room = await Room.create()
    await token.rooms.add(room)
    user = await User.get_or_none(id=user_id)
    if not user:
        raise HTTPException(status_code=404, detail="Cannot find user")
    await user.rooms.add(room)
    await room.fetch_related("users")
    return room
