"""HTTP-маршрути (docs/api-contract.md). Лише виклик сервісу та коди відповіді."""

import time

from fastapi import APIRouter, Query, Request, status

from app.schemas import (
    CommentCreate,
    CommentOut,
    IssueCreate,
    IssueOut,
    IssueUpdate,
    Priority,
    Status,
    StatusChange,
    UserOut,
)
from app.services import IssueService
from app.triage import TriageOut

router = APIRouter()


def service(request: Request) -> IssueService:
    return request.app.state.service


@router.get("/users", response_model=list[UserOut])
def list_users(request: Request):
    return service(request).list_users()


@router.post("/issues", response_model=IssueOut, status_code=status.HTTP_201_CREATED)
def create_issue(body: IssueCreate, request: Request):
    return service(request).create_issue(body)


@router.get("/issues", response_model=list[IssueOut])
def list_issues(
    request: Request,
    status_filter: Status | None = Query(None, alias="status"),
    priority: Priority | None = Query(None),
):
    return service(request).list_issues(status_filter, priority)


@router.get("/issues/{issue_id}", response_model=IssueOut)
def get_issue(issue_id: int, request: Request):
    return service(request).get_issue(issue_id)


@router.patch("/issues/{issue_id}", response_model=IssueOut)
def update_issue(issue_id: int, body: IssueUpdate, request: Request):
    return service(request).update_issue(issue_id, body)


@router.patch("/issues/{issue_id}/status", response_model=IssueOut)
def change_status(issue_id: int, body: StatusChange, request: Request):
    return service(request).change_status(issue_id, body.status)


@router.post(
    "/issues/{issue_id}/comments",
    response_model=CommentOut,
    status_code=status.HTTP_201_CREATED,
)
def add_comment(issue_id: int, body: CommentCreate, request: Request):
    return service(request).add_comment(issue_id, body)


@router.get("/issues/{issue_id}/comments", response_model=list[CommentOut])
def list_comments(issue_id: int, request: Request):
    return service(request).list_comments(issue_id)


@router.post("/issues/{issue_id}/triage", response_model=TriageOut)
def triage_issue(issue_id: int, request: Request):
    """FR-08: порада без зміни заявки. 404 — до будь-якого звернення до провайдера."""
    started = time.perf_counter()
    issue = service(request).get_issue(issue_id)
    return request.app.state.triage.triage(issue, started).out()
