from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.api.schemas.guest import GuestCreate, GuestResponse
from app.commands.guests import create_guest
from app.queries.guests import search_guests, get_guest_history

router = APIRouter(prefix="/guests", tags=["Гости"])


@router.get("/search")
def search(q: str = Query(min_length=1), db: Session = Depends(get_db)) -> list[dict]:
    return search_guests(db, q)


@router.post("", response_model=GuestResponse)
def create(payload: GuestCreate, db: Session = Depends(get_db)):
    return create_guest(db, payload)

@router.get("/{guest_id}/history")
def history(guest_id: int, db: Session = Depends(get_db)):
    return get_guest_history(db, guest_id)