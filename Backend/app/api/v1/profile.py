"""Profile, saved facts, preferences, activity and account deletion."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status

from app.api.deps import get_current_user
from app.db.store import Store, get_store
from app.models.enums import APPROVED_FACT_STATUSES, FactStatus
from app.schemas.auth import (
    AccountDeleteRequest,
    ActivityList,
    FactCreate,
    FactUpdate,
    Preferences,
    PreferencesUpdate,
    ProfileResponse,
    SavedFact,
    UserAccount,
)

router = APIRouter(tags=["profile"])


def _user_account(user: dict) -> UserAccount:
    return UserAccount(
        id=user["id"],
        email=user["email"],
        full_name=user.get("full_name") or "",
        preferred_language=user.get("preferred_language") or "en",
        auth_provider=user.get("auth_provider") or "local",
        created_at=user["created_at"],
    )


def profile_payload(store: Store, user: dict) -> ProfileResponse:
    return ProfileResponse(
        user=_user_account(user),
        preferences=Preferences(**store.get_preferences(user["id"])),
        facts=[SavedFact(**fact) for fact in store.list_facts(user["id"])],
    )


@router.get("/profile", response_model=ProfileResponse)
def read_profile(user: dict = Depends(get_current_user), store: Store = Depends(get_store)) -> ProfileResponse:
    return profile_payload(store, user)


@router.put("/profile/preferences", response_model=Preferences)
def update_preferences(
    request: PreferencesUpdate,
    user: dict = Depends(get_current_user),
    store: Store = Depends(get_store),
) -> Preferences:
    values = request.model_dump(exclude_none=True)
    preferences = store.update_preferences(user["id"], values)
    if "language" in values:
        with_language = store.update_preferences(user["id"], {"language": values["language"]})
        preferences = with_language
    return Preferences(**preferences)


@router.get("/profile/facts", response_model=list[SavedFact])
def list_facts(user: dict = Depends(get_current_user), store: Store = Depends(get_store)) -> list[SavedFact]:
    return [SavedFact(**fact) for fact in store.list_facts(user["id"])]


@router.post("/profile/facts", response_model=SavedFact, status_code=201)
def create_fact(
    request: FactCreate,
    user: dict = Depends(get_current_user),
    store: Store = Depends(get_store),
) -> SavedFact:
    status_value = request.status
    if request.confirm_now:
        status_value = (
            FactStatus.DOCUMENT_CONFIRMED.value
            if request.source == "document_ocr"
            else FactStatus.USER_CONFIRMED.value
        )
    fact = store.create_fact(
        user["id"],
        {
            "field_key": request.field_key,
            "label": request.label,
            "value": request.value,
            "language": request.language,
            "status": status_value,
            "source": request.source,
        },
    )
    store.add_activity(user["id"], "profile", f"Saved information: {fact['label']}.")
    return SavedFact(**fact)


@router.patch("/profile/facts/{fact_id}", response_model=SavedFact)
def update_fact(
    fact_id: str,
    request: FactUpdate,
    user: dict = Depends(get_current_user),
    store: Store = Depends(get_store),
) -> SavedFact:
    updated = store.update_fact(user["id"], fact_id, request.model_dump(exclude_none=True))
    if updated is None:
        raise HTTPException(status_code=404, detail="That saved item was not found.")
    store.add_activity(user["id"], "profile", f"Updated information: {updated['label']}.")
    return SavedFact(**updated)


@router.post("/profile/facts/{fact_id}/confirm", response_model=SavedFact)
def confirm_fact(
    fact_id: str,
    user: dict = Depends(get_current_user),
    store: Store = Depends(get_store),
) -> SavedFact:
    fact = store.get_fact(user["id"], fact_id)
    if fact is None:
        raise HTTPException(status_code=404, detail="That saved item was not found.")
    new_status = (
        FactStatus.DOCUMENT_CONFIRMED.value
        if fact["source"] == "document_ocr"
        else FactStatus.USER_CONFIRMED.value
    )
    updated = store.update_fact(user["id"], fact_id, {"status": new_status})
    assert updated is not None
    store.add_activity(user["id"], "profile", f"Confirmed information: {updated['label']}.")
    return SavedFact(**updated)


@router.post("/profile/facts/{fact_id}/reject", response_model=SavedFact)
def reject_fact(
    fact_id: str,
    user: dict = Depends(get_current_user),
    store: Store = Depends(get_store),
) -> SavedFact:
    updated = store.update_fact(user["id"], fact_id, {"status": FactStatus.REJECTED.value})
    if updated is None:
        raise HTTPException(status_code=404, detail="That saved item was not found.")
    store.add_activity(user["id"], "profile", f"Rejected information: {updated['label']}.")
    return SavedFact(**updated)


@router.delete("/profile/facts/{fact_id}", status_code=204)
def delete_fact(
    fact_id: str,
    user: dict = Depends(get_current_user),
    store: Store = Depends(get_store),
) -> None:
    if not store.delete_fact(user["id"], fact_id):
        raise HTTPException(status_code=404, detail="That saved item was not found.")
    store.add_activity(user["id"], "profile", "Deleted a saved information item.")


@router.get("/profile/activity", response_model=ActivityList)
def read_activity(user: dict = Depends(get_current_user), store: Store = Depends(get_store)) -> ActivityList:
    return ActivityList(activity=store.list_activity(user["id"]))


@router.delete("/profile/activity", status_code=204)
def clear_activity(user: dict = Depends(get_current_user), store: Store = Depends(get_store)) -> None:
    store.clear_activity(user["id"])


@router.post("/profile/account/delete", status_code=204)
def delete_account(
    request: AccountDeleteRequest,
    user: dict = Depends(get_current_user),
    store: Store = Depends(get_store),
) -> None:
    from app.services.document_service import delete_user_documents

    if user["auth_provider"] == "demo":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The shared demo account cannot be deleted. Create your own account instead.",
        )
    delete_user_documents(store, user["id"])
    store.delete_user(user["id"])


@router.get("/profile/fact-statuses")
def fact_statuses() -> dict[str, list[str]]:
    return {
        "approved_for_reuse": sorted(APPROVED_FACT_STATUSES),
        "all": [item.value for item in FactStatus],
    }
