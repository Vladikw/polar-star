from datetime import date, datetime, time
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.schemas.room import (
    AvailableRoomResponse,
    FloorPlanRoomResponse,
    RoomResponse,
    RoomSearchRequest,
    RoomStatusChange,
    RoomStatusResponse,
)
from app.commands.rooms import ChangeRoomStatus, change_room_status
from app.db.session import get_db
from app.queries.rooms import (
    find_available_rooms,
    get_floor_plan,
    get_room,
    list_room_statuses,
    list_rooms,
)

from app.core.permissions import require_permission

router = APIRouter(prefix="/rooms", tags=["Номера"])

CHECK_IN_TIME = time(14, 0)
CHECK_OUT_TIME = time(12, 0)


@router.get("/available", response_model=list[AvailableRoomResponse])
def available_rooms(
    params: Annotated[RoomSearchRequest, Query()],
    wishes: str | None = None,
    db: Session = Depends(get_db),
):
    check_in = datetime.combine(params.check_in, CHECK_IN_TIME)
    check_out = datetime.combine(params.check_out, CHECK_OUT_TIME)

    return find_available_rooms(
        db,
        check_in,
        check_out,
        params.guests_count,
        params.hotel_id,
        wishes,
    )


@router.get("/plan", response_model=list[FloorPlanRoomResponse])
def floor_plan(
    hotel_id: int,
    floor: int,
    check_in: date,
    check_out: date,
    db: Session = Depends(get_db),
):
    if check_out <= check_in:
        raise HTTPException(
            status_code=422,
            detail="Дата выезда должна быть позже даты заезда",
        )

    return get_floor_plan(
        db,
        hotel_id,
        floor,
        datetime.combine(check_in, CHECK_IN_TIME),
        datetime.combine(check_out, CHECK_OUT_TIME),
    )


@router.get("", response_model=list[RoomResponse])
def index(
    hotel_id: int | None = None,
    status: str | None = None,
    floor: int | None = None,
    db: Session = Depends(get_db),
):
    return list_rooms(
        db,
        hotel_id=hotel_id,
        status=status,
        floor=floor,
    )


@router.get("/statuses", response_model=list[RoomStatusResponse])
def statuses(
    db: Session = Depends(get_db),
    current_employee=Depends(require_permission("rooms.read")),
):
    return list_room_statuses(db)


@router.get("/{room_id}", response_model=RoomResponse)
def show(
    room_id: int,
    db: Session = Depends(get_db),
    current_employee=Depends(require_permission("rooms.read")),
):
    return get_room(db, room_id)


@router.patch("/{room_id}/status", response_model=RoomResponse)
def update_status(
    room_id: int,
    payload: RoomStatusChange,
    db: Session = Depends(get_db),
    current_employee=Depends(require_permission("rooms.status")),
):
    change_room_status(
        db,
        room_id,
        ChangeRoomStatus(**payload.model_dump()),
    )
    return get_room(db, room_id)