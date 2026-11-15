from datetime import datetime
from fastapi import APIRouter, Depends, status, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.api.schemas.booking import (
    BookingCreate, BookingResponse, BookingShortResponse,
    BookingUpdateDates, BookingListItem, BookingFilter,
)
from app.api.schemas.room import AvailableRoomResponse
from app.commands.bookings import (
    CreateBooking, create_booking, cancel_booking, get_booking,
    confirm_booking, check_in_booking, check_out_booking, change_dates,
)
from app.queries.rooms import find_available_rooms
from app.queries.bookings import list_bookings

router = APIRouter(prefix="/bookings", tags=["Бронирования"])


@router.get("/available", response_model=list[AvailableRoomResponse])
def available_rooms(
    check_in: datetime, check_out: datetime,
    guests_count: int = Query(ge=1),
    hotel_id: int | None = None, wishes: str | None = None,
    db: Session = Depends(get_db),
):
    return find_available_rooms(db, check_in, check_out, guests_count, hotel_id, wishes)


@router.get("", response_model=list[BookingListItem])
def index(filter: BookingFilter = Depends(), db: Session = Depends(get_db)):
    return list_bookings(db, **filter.model_dump())


@router.post("", response_model=BookingResponse, status_code=status.HTTP_201_CREATED)
def create(payload: BookingCreate, db: Session = Depends(get_db)):
    guest_id = payload.guest_id
    if guest_id is None and payload.guest is not None:
        from app.commands.guests import CreateGuest, create_guest
        guest_id = create_guest(db, CreateGuest(**payload.guest.model_dump()))["id"]

    cmd = CreateBooking(
        guest_id=guest_id, room_id=payload.room_id,
        check_in=datetime.combine(payload.check_in, datetime.min.time()),
        check_out=datetime.combine(payload.check_out, datetime.min.time()),
        guests_count=payload.guests_count,
    )
    result = create_booking(db, cmd)
    return get_booking(db, result["id"])


@router.get("/{booking_id}", response_model=BookingResponse)
def show(booking_id: int, db: Session = Depends(get_db)):
    return get_booking(db, booking_id)


@router.post("/{booking_id}/confirm", status_code=status.HTTP_204_NO_CONTENT)
def confirm(booking_id: int, db: Session = Depends(get_db)):
    confirm_booking(db, booking_id)


@router.post("/{booking_id}/check-in", status_code=status.HTTP_204_NO_CONTENT)
def check_in(booking_id: int, db: Session = Depends(get_db)):
    check_in_booking(db, booking_id)


@router.post("/{booking_id}/check-out", status_code=status.HTTP_204_NO_CONTENT)
def check_out(booking_id: int, db: Session = Depends(get_db)):
    check_out_booking(db, booking_id)


@router.put("/{booking_id}/dates", status_code=status.HTTP_204_NO_CONTENT)
def update_dates(booking_id: int, payload: BookingUpdateDates, db: Session = Depends(get_db)):
    change_dates(
        db, booking_id,
        datetime.combine(payload.check_in, datetime.min.time()),
        datetime.combine(payload.check_out, datetime.min.time()),
    )


@router.post("/{booking_id}/cancel", status_code=status.HTTP_204_NO_CONTENT)
def cancel(booking_id: int, db: Session = Depends(get_db)):
    cancel_booking(db, booking_id)