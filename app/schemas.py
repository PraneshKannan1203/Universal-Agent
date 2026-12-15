from pydantic import BaseModel, Field
from typing import Literal


class SearchRequest(BaseModel):
    query: str = Field(min_length=2, max_length=2000)
    platforms: list[str] = Field(default_factory=list)
    date_range: str = "all"
    language: str = "all"
    sentiment: str = "all"


class SearchAccepted(BaseModel):
    search_id: str
    status: str
    interpretation: dict


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=4000)


class ChatRequest(BaseModel):
    messages: list[ChatMessage] = Field(min_length=1, max_length=20)


class ChatResponse(BaseModel):
    reply: str
    model: str
