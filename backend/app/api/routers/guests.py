
from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.core.permissions import require_permission
from app.api.schemas.guest import GuestCreate, GuestResponse, GuestUpdate
from app.commands.guests import create_guest, update_guest
from app.queries.guests import search_guests, get_guest_history

router = APIRouter(prefix="/guests", tags=["Гости"])


@router.get("/search")
def search(
    q: str = Query(min_length=1),
    db: Session = Depends(get_db),
    employee=Depends(require_permission("guests.read")),
) -> list[dict]:
    return search_guests(db, q)


@router.get("/{guest_id}/history")
def guest_history(
    guest_id: int,
    db: Session = Depends(get_db),
    employee=Depends(require_permission("guests.read")),
) -> list[dict]:
    history = get_guest_history(db, guest_id)

    if history is None:
        raise HTTPException(
            status_code=404,
            detail="Гость не найден"
        )

    return history


@router.post("", response_model=GuestResponse)
def create(
    payload: GuestCreate,
    db: Session = Depends(get_db),
    employee=Depends(require_permission("guests.create")),
):
    return create_guest(db, payload)


@router.patch("/{guest_id}", response_model=GuestResponse)
def update(
    guest_id: int,
    payload: GuestUpdate,
    db: Session = Depends(get_db),
    employee=Depends(require_permission("guests.update")),
):
    guest = update_guest(db, guest_id, payload)

    if guest is None:
        raise HTTPException(
            status_code=404,
            detail="Гость не найден"
        )

    return guest
