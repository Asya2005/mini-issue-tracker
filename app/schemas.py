"""Схеми входу й відповіді (форма даних — docs/requirements.md §4)."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, StrictStr, field_validator

Status = Literal["OPEN", "IN_PROGRESS", "CLOSED"]
Priority = Literal["low", "medium", "high"]

TITLE_MIN, TITLE_MAX = 3, 120
DESCRIPTION_MAX = 2000


class InputModel(BaseModel):
    """Невідомі JSON-поля відхиляються (R-02, R-03)."""

    model_config = ConfigDict(extra="forbid")


def normalize_title(value: str) -> str:
    """R-01: strip, далі довжина 3..120 включно."""
    value = value.strip()
    if not TITLE_MIN <= len(value) <= TITLE_MAX:
        raise ValueError(
            f"title must be {TITLE_MIN}..{TITLE_MAX} characters after trimming"
        )
    return value


class IssueCreate(InputModel):
    title: StrictStr
    description: StrictStr = Field("", max_length=DESCRIPTION_MAX)
    priority: Priority = "medium"

    _title = field_validator("title")(normalize_title)


class UserOut(BaseModel):
    id: int
    name: str


class IssueOut(BaseModel):
    id: int
    title: str
    description: str
    status: Status
    priority: Priority
    assignee_id: int | None
    created_at: str
