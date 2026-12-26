"""HTTP-маршрути (docs/api-contract.md). Лише виклик сервісу та коди відповіді."""

from fastapi import APIRouter, Request, status

from app.schemas import CommentCreate, CommentOut, IssueCreate, IssueOut, UserOut
from app.services import IssueService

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
def list_issues(request: Request):
    return service(request).list_issues()


@router.get("/issues/{issue_id}", response_model=IssueOut)
def get_issue(issue_id: int, request: Request):
    return service(request).get_issue(issue_id)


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
