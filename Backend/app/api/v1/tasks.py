"""Task inspection, approval and fill-result reporting."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from app.api.deps import get_current_user
from app.db.store import Store, get_store
from app.schemas.forms import (
    ApproveRequest,
    ApproveResponse,
    FillResultRequest,
    FillResultResponse,
)
from app.schemas.voice import TaskRecord
from app.services.conversation_service import approve_task, complete_fill, task_record

router = APIRouter(prefix="/tasks", tags=["tasks"])


@router.get("/{task_id}", response_model=TaskRecord)
def get_task(
    task_id: str,
    user: dict = Depends(get_current_user),
    store: Store = Depends(get_store),
) -> TaskRecord:
    from fastapi import HTTPException

    task = store.get_task(user["id"], task_id)
    if not task:
        raise HTTPException(status_code=404, detail="That task could not be found.")
    return task_record(task)


@router.post("/{task_id}/approve", response_model=ApproveResponse)
def approve(
    task_id: str,
    request: ApproveRequest,
    user: dict = Depends(get_current_user),
    store: Store = Depends(get_store),
) -> ApproveResponse:
    return approve_task(store=store, user=user, task_id=task_id, request=request)


@router.post("/{task_id}/fill-result", response_model=FillResultResponse)
def fill_result(
    task_id: str,
    request: FillResultRequest,
    user: dict = Depends(get_current_user),
    store: Store = Depends(get_store),
) -> FillResultResponse:
    return complete_fill(store=store, user=user, task_id=task_id, request=request)
