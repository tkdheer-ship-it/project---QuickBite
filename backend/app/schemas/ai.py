from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class AIInsightRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    prompt_type: Literal["summary", "insights"]
    question: str | None = Field(default=None, max_length=500)

    @field_validator("question")
    @classmethod
    def strip_question(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        return value or None


class AIInsightResponse(BaseModel):
    prompt_type: Literal["summary", "insights"]
    answer: str
    orders_considered: int
