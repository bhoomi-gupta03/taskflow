from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.models import Task, User
from app.schemas import (
    Stats,
    Status,
    StatusChange,
    TaskCreate,
    TaskOut,
    TaskPage,
    TaskUpdate,
)

router = APIRouter(prefix="/tasks", tags=["tasks"])

# The review workflow. A task can only move along these paths.
ALLOWED_TRANSITIONS = {
    "todo": ["in_progress"],
    "in_progress": ["in_review", "todo"],
    "in_review": ["done", "in_progress"],  # in_review -> in_progress = sent back
    "done": [],
}


def get_owned_task(db: Session, task_id: int, user: User) -> Task:
    """Fetch a task only if it belongs to the user. Others get a 404, not a 403,
    so the API does not reveal which task ids exist."""
    task = db.query(Task).filter(Task.id == task_id, Task.owner_id == user.id).first()
    if task is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Task not found")
    return task


@router.get("/stats", response_model=Stats)
def task_stats(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    rows = (
        db.query(Task.status, func.count(Task.id))
        .filter(Task.owner_id == user.id)
        .group_by(Task.status)
        .all()
    )
    counts = {"todo": 0, "in_progress": 0, "in_review": 0, "done": 0}
    for task_status, count in rows:
        counts[task_status] = count
    return Stats(**counts, total=sum(counts.values()))


@router.get("", response_model=TaskPage)
def list_tasks(
    status_filter: Optional[Status] = Query(default=None, alias="status"),
    q: Optional[str] = Query(default=None, max_length=100),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=50),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    query = db.query(Task).filter(Task.owner_id == user.id)
    if status_filter:
        query = query.filter(Task.status == status_filter)
    if q:
        query = query.filter(Task.title.ilike(f"%{q}%"))
    total = query.count()
    items = (
        query.order_by(Task.created_at.desc(), Task.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return TaskPage(items=items, total=total, page=page, page_size=page_size)


@router.post("", response_model=TaskOut, status_code=status.HTTP_201_CREATED)
def create_task(
    payload: TaskCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    task = Task(**payload.model_dump(), owner_id=user.id)
    db.add(task)
    db.commit()
    db.refresh(task)
    return task


@router.get("/{task_id}", response_model=TaskOut)
def get_task(
    task_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return get_owned_task(db, task_id, user)


@router.patch("/{task_id}", response_model=TaskOut)
def update_task(
    task_id: int,
    payload: TaskUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    task = get_owned_task(db, task_id, user)
    for field, value in payload.model_dump(exclude_unset=True).items():
        if field == "title" and value is None:
            continue
        setattr(task, field, value)
    db.commit()
    db.refresh(task)
    return task


@router.patch("/{task_id}/status", response_model=TaskOut)
def change_status(
    task_id: int,
    payload: StatusChange,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    task = get_owned_task(db, task_id, user)
    if payload.status not in ALLOWED_TRANSITIONS[task.status]:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            f"Cannot move a task from '{task.status}' to '{payload.status}'",
        )
    sending_back = task.status == "in_review" and payload.status == "in_progress"
    if sending_back and not payload.review_note:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            "A review note is required when sending a task back",
        )
    task.status = payload.status
    if payload.review_note:
        task.review_note = payload.review_note
    db.commit()
    db.refresh(task)
    return task


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(
    task_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    task = get_owned_task(db, task_id, user)
    db.delete(task)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
