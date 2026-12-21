from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.schemas.room_type import RoomTypeCreate, RoomTypeResponse, RoomTypeUpdate
from app.commands.room_types import create_room_type, update_room_type
from app.db.session import get_db
from app.queries.room_types import get_room_type, list_room_types

from app.core.permissions import require_permission

router = APIRouter(prefix="/room-types", tags=["Типы номеров"])

@router.get("", response_model=list[RoomTypeResponse])
def index(db: Session = Depends(get_db)):
    return list_room_types(db)

@router.get("/{room_type_id}", response_model=RoomTypeResponse)
def show(room_type_id: int, db: Session = Depends(get_db)):
    return get_room_type(db, room_type_id)

@router.post("", response_model=RoomTypeResponse, status_code=status.HTTP_201_CREATED)
def create(
    payload: RoomTypeCreate,
    db: Session = Depends(get_db),
    current_employee=Depends(require_permission("room_types.manage")),
):
    return create_room_type(db, payload)

@router.put("/{room_type_id}", response_model=RoomTypeResponse)
def update(
    room_type_id: int,
    payload: RoomTypeUpdate,
    db: Session = Depends(get_db),
    current_employee=Depends(require_permission("room_types.manage")),
):
    return update_room_type(db, room_type_id, payload)