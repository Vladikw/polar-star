from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.schemas.room import RoomResponse, RoomStatusChange, RoomStatusResponse
from app.commands.rooms import ChangeRoomStatus, change_room_status
from app.db.session import get_db
from app.queries.rooms import get_room, list_room_statuses, list_rooms

router = APIRouter(prefix="/rooms", tags=["Номера"])

@router.get("", response_model=list[RoomResponse])
def index(
    hotel_id: int | None = None,
    status: str | None = None,
    floor: int | None = None,
    db: Session = Depends(get_db),
):
    return list_rooms(db, hotel_id=hotel_id, status=status, floor=floor)

@router.get("/statuses", response_model=list[RoomStatusResponse])
def statuses(db: Session = Depends(get_db)):
    return list_room_statuses(db)

@router.get("/{room_id}", response_model=RoomResponse)
def show(room_id: int, db: Session = Depends(get_db)):
    return get_room(db, room_id)

@router.patch("/{room_id}/status", response_model=RoomResponse)
def update_status(room_id: int, payload: RoomStatusChange, db: Session = Depends(get_db)):
    change_room_status(db, room_id, ChangeRoomStatus(**payload.model_dump()))
    return get_room(db, room_id)