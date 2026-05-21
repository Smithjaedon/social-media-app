import uuid

from fastapi_pagination import default
from tortoise import fields
from tortoise.models import Model


class User(Model):
    id = fields.UUIDField(pk=True, default=uuid.uuid4)
    display_name = fields.CharField(max_length=255, null=True)
    username = fields.CharField(max_length=255, unique=True, index=True)
    bio = fields.TextField(max_length=255, null=True)
    email = fields.CharField(max_length=255)
    hashed_password = fields.CharField(max_length=255)
    disabled = fields.BooleanField(default=False)
    rooms: fields.ReverseRelation["Room"]

    posts: fields.ReverseRelation["Post"]

    class Meta:
        table = "users"


class Post(Model):
    id = fields.UUIDField(pk=True, default=uuid.uuid4)
    title = fields.CharField(max_length=255, null=True)
    content = fields.TextField()
    created_at = fields.DatetimeField(auto_now_add=True)
    updated_at = fields.DatetimeField(auto_now=True)

    author: fields.ForeignKeyRelation[User] = fields.ForeignKeyField(
        "models.User", related_name="posts"
    )
    comments: fields.ReverseRelation["Comment"]
    likes: fields.ReverseRelation["Like"]

    class Meta:
        table = "posts"


class Comment(Model):
    id = fields.UUIDField(pk=True, default=uuid.uuid4)
    content = fields.TextField()
    created_at = fields.DatetimeField(auto_now_add=True)

    post: fields.ForeignKeyRelation[Post] = fields.ForeignKeyField(
        "models.Post", related_name="comments"
    )
    author: fields.ForeignKeyRelation[User] = fields.ForeignKeyField(
        "models.User", related_name="comments"
    )
    likes: fields.ReverseRelation["Like"]

    class Meta:
        table = "comments"


class Like(Model):
    id = fields.IntField(pk=True)

    user: fields.ForeignKeyRelation[User] = fields.ForeignKeyField(
        "models.User", related_name="likes"
    )
    post: fields.ForeignKeyRelation[Post] = fields.ForeignKeyField(
        "models.Post", related_name="likes", null=True
    )
    comment: fields.ForeignKeyRelation[Comment] = fields.ForeignKeyField(
        "models.Comment", related_name="likes", null=True
    )

    class Meta:
        table = "likes"


class Follow(Model):
    id = fields.UUIDField(pk=True, default=uuid.uuid4)
    follower: fields.ForeignKeyRelation[User] = fields.ForeignKeyField(
        "models.User", related_name="following"
    )
    following: fields.ForeignKeyRelation[User] = fields.ForeignKeyField(
        "models.User", related_name="followers"
    )

    class Meta:
        table = "follow"
        unique_together = ("follower", "following")


# websocket
#
class Room(Model):
    id = fields.UUIDField(pk=True, default=uuid.uuid4)
    name = fields.CharField(max_length=100, unique=True, null=True)
    created_at = fields.DatetimeField(auto_now_add=True)
    is_group = fields.BooleanField(default=False)
    messages: fields.ReverseRelation["Message"]
    members: fields.ManyToManyRelation[User] = fields.ManyToManyField(
        "models.User", related_name="rooms"
    )

    class Meta:
        table = "rooms"


class Message(Model):
    id = fields.UUIDField(pk=True, default=uuid.uuid4)
    content = fields.TextField()
    timestamp = fields.DatetimeField(auto_now_add=True)
    sender: fields.ForeignKeyRelation[User] = fields.ForeignKeyField(
        "models.User", related_name="sent_messages"
    )
    room: fields.ForeignKeyRelation[Room] = fields.ForeignKeyField(
        "models.Room", related_name="messages"
    )

    class Meta:
        table = "messages"


class Notification(Model):
    id = fields.UUIDField(default=uuid.uuid4, pk=True)
    recipient: fields.ForeignKeyRelation[User] = fields.ForeignKeyField(
        "models.User", related_name="notifications"
    )
    notification_type = fields.CharField(max_length=50)
    content = fields.CharField(max_length=255)
    is_read = fields.BooleanField(default=False)
    created_at = fields.DatetimeField(auto_now_add=True)

    class Meta:
        table = "notifications"
