"""Схеми входу й відповіді (форма даних — docs/requirements.md §4)."""

from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StrictInt,
    StrictStr,
    field_validator,
    model_validator,
)

Status = Literal["OPEN", "IN_PROGRESS", "CLOSED"]
Priority = Literal["low", "medium", "high"]

TITLE_MIN, TITLE_MAX = 3, 120
DESCRIPTION_MAX = 2000
COMMENT_MAX = 1000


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


class IssueUpdate(InputModel):
    """PATCH: усі поля необов'язкові; явний null дозволений лише для assignee_id (R-33, R-34)."""

    # Типове None не валідується, а явний null для StrictStr/Priority — помилка 422.
    title: StrictStr = None
    description: StrictStr = Field(None, max_length=DESCRIPTION_MAX)
    priority: Priority = None
    assignee_id: StrictInt | None = None

    _title = field_validator("title")(normalize_title)

    @model_validator(mode="after")
    def at_least_one_field(self):
        if not self.model_fields_set:
            raise ValueError("at least one field must be provided")  # R-35
        return self


class StatusChange(InputModel):
    status: Status


def normalize_comment_text(value: str) -> str:
    """D-07: strip, далі 1..1000 символів."""
    value = value.strip()
    if not 1 <= len(value) <= COMMENT_MAX:
        raise ValueError(f"text must be 1..{COMMENT_MAX} characters after trimming")
    return value


class CommentCreate(InputModel):
    author_id: StrictInt
    text: StrictStr

    _text = field_validator("text")(normalize_comment_text)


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


class CommentOut(BaseModel):
    id: int
    issue_id: int
    author_id: int
    text: str
    created_at: str
