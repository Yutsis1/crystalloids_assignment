from datetime import datetime

from pydantic import BaseModel, Field


class PostCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    content: str = Field(..., min_length=1)
    user_name: str = Field(..., min_length=1)


class PostUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    content: str | None = Field(default=None, min_length=1)


class PostResponse(BaseModel):
    id: int
    title: str
    content: str
    user_name: str
    created_at: datetime
    updated_at: datetime

class UserData(BaseModel):
    user_name: str = Field(..., min_length=1)
    userID: str = Field(..., min_length=1)