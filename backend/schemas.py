from datetime import datetime
from pydantic import BaseModel, Field, ConfigDict, field_validator


class UserForm(BaseModel):
    username: str = Field(min_length=3, max_length=50)
    password: str = Field(min_length=8)


class TweetCreate(BaseModel):
    content: str = Field(min_length=1, max_length=280)


class TweetResponse(BaseModel):
    id: int
    username: str
    content: str
    created_at: datetime
    likes: int = 0
    liked_by_me: bool = False

    model_config = ConfigDict(from_attributes=True)

    @field_validator("likes", mode="before")
    @classmethod
    def count_likes(cls, v):
        if isinstance(v, (list, set)):
            return len(v)
        return v


class TweetCreateResponse(BaseModel):
    message: str
    tweet: TweetResponse


class LikeResponse(BaseModel):
    message: str
    liked: bool
    likes: int
