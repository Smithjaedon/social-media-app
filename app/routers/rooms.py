import uuid

from fastapi import APIRouter, HTTPException
from fastapi_pagination import Page, paginate

from app.auth import TokenDep
from app.models import Room, User
from app.schemas import RoomNameChange, RoomRead

router = APIRouter()


@router.get("/rooms", response_model=Page[RoomRead])
async def get_rooms(token: TokenDep):
    return paginate(await Room.all())


@router.get("/room/{room_id}/members")
async def get_room_messages(room_id: uuid.UUID, token: TokenDep):
    room = await Room.get_or_none(id=room_id).prefetch_related("members")
    if not room:
        raise HTTPException(status_code=404, detail="Cannot find room")
    return room.members


@router.post("/rooms/{user_id}", response_model=RoomRead)
async def create_room(user_id: uuid.UUID, token: TokenDep):
    room = await Room.create()
    await room.members.add(token)
    user = await User.get_or_none(id=user_id)
    if not user:
        raise HTTPException(status_code=404, detail="Cannot find user")
    await room.members.add(user)
    await room.fetch_related("members")
    room.name = f"{token.username} and {user.username}"
    await room.save()
    return room


@router.post("/rooms", response_model=RoomRead)
async def create_room_group(token: TokenDep):
    room = await Room.create()
    await room.members.add(token)
    await room.fetch_related("members")
    room.name = f"Group Chat {room.id}"
    room.is_group = True
    await room.save()
    return room


@router.patch("/room/{client_id}/{room_id}", response_model=RoomRead)
async def add_to_room_group(client_id: uuid.UUID, room_id: uuid.UUID, token: TokenDep):
    room = await Room.get_or_none(id=room_id).prefetch_related("members")
    if not room:
        raise HTTPException(status_code=404, detail="Cannot find room")
    user = await User.get_or_none(id=client_id)
    if not user:
        raise HTTPException(status_code=404, detail="Cannot find user")
    await room.members.add(user)
    await room.save()
    return room


@router.get("/rooms/{room_id}")
async def get_room(room_id: uuid.UUID, token: TokenDep):
    room = Room.get_or_none(id=room_id).prefetch_related("members", "messages__sender")
    if not room:
        raise HTTPException(status_code=404, detail="Cannot find room")
    return room


@router.get("/rooms/by-username/{username}", response_model=Page[RoomRead])
async def get_rooms_by_username(username: str, token: TokenDep):
    rooms = await Room.filter(members__username=username).prefetch_related("members")
    return paginate(rooms)


@router.delete("/rooms/{room_id}")
async def delete_room(room_id: uuid.UUID, token: TokenDep):
    room = await Room.get_or_none(id=room_id)
    if not room:
        raise HTTPException(status_code=404, detail="Cannot find room")
    await room.delete()
    return room


@router.patch("/room/name/{room_id}", response_model=RoomRead)
async def change_room_name(room_id: uuid.UUID, body: RoomNameChange, token: TokenDep):
    room = await Room.get_or_none(id=room_id).prefetch_related("members")
    if not room:
        raise HTTPException(status_code=404, detail="Cannot find room")
    room.name = body.name
    await room.save()
    return room
