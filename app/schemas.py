import re
from typing import Literal

from pydantic import BaseModel, Field, field_validator


ALLOWED_PLATFORMS = {
    "reddit",
    "x",
    "instagram",
    "linkedin",
    "youtube",
    "google",
    "web",
}


class SearchRequest(BaseModel):
    query: str = Field(min_length=2, max_length=2000)
    platforms: list[str] = Field(default_factory=list, max_length=len(ALLOWED_PLATFORMS))
    date_range: str = Field(default="all", max_length=32)
    language: str = Field(default="all", max_length=16)
    sentiment: Literal["all", "positive", "negative", "neutral"] = "all"

    @field_validator("query")
    @classmethod
    def normalize_query(cls, value: str) -> str:
        normalized = value.strip()
        if len(normalized) < 2:
            raise ValueError("Query must contain at least two non-whitespace characters")
        return normalized

    @field_validator("platforms")
    @classmethod
    def validate_platforms(cls, values: list[str]) -> list[str]:
        invalid = sorted(set(values) - ALLOWED_PLATFORMS)
        if invalid:
            raise ValueError(f"Unsupported platforms: {', '.join(invalid)}")
        return list(dict.fromkeys(values))

    @field_validator("date_range")
    @classmethod
    def validate_date_range(cls, value: str) -> str:
        if value in {"all", "today"}:
            return value
        match = re.fullmatch(r"last_(\d+)_(day|days|week|weeks|month|months)", value)
        if not match or not 1 <= int(match.group(1)) <= 3650:
            raise ValueError("Unsupported date range")
        return value

    @field_validator("language")
    @classmethod
    def validate_language(cls, value: str) -> str:
        if value == "all" or re.fullmatch(r"[A-Za-z]{2,3}(?:-[A-Za-z0-9]{2,8})*", value):
            return value
        raise ValueError("Language must be 'all' or a language tag such as 'en' or 'en-US'")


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
