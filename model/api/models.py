from datetime import datetime

from pydantic import BaseModel, Field


class CommentCreate(BaseModel):
    content: str = Field(..., min_length=1)


class CommentResponse(BaseModel):
    username: str
    content: str
    created_at: datetime


class PostCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    content: str = Field(..., min_length=1)


class PostUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    content: str | None = Field(default=None, min_length=1)

class LikeResponse(BaseModel):
    username: str
    created_at: datetime

class PostResponse(BaseModel):
    id: int
    title: str
    content: str
    username: str
    comments: list[CommentResponse] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime
    likes: list[LikeResponse] = Field(default_factory=list)


class UserData(BaseModel):
    user_name: str = Field(..., min_length=1)
    userID: str = Field(..., min_length=1)

class LikePatch(BaseModel):
    post_id: int
    username: str = Field(..., min_length=1)

