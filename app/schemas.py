from pydantic import BaseModel, Field
from typing import Optional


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
