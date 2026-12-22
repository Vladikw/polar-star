from datetime import datetime
from fastapi import APIRouter, Depends, status, Query
from sqlalchemy.orm import Session
from app.core.exceptions import InvalidDateRangeException

from app.db.session import get_db

from app.api.schemas.booking import (
    BookingCreate, BookingResponse, BookingResponsibleUpdate,
    BookingUpdateDates, BookingUpdate, BookingListItem, BookingFilter, ResponsibleCandidate
)
from app.api.schemas.room import AvailableRoomResponse
from app.api.schemas.guest import GuestCreate


from app.core.permissions import (
    require_permission,
    require_optional_permission,
)

from app.commands.bookings import (
    CreateBooking,
    UpdateBooking,
    create_booking,
    cancel_booking,
    get_booking,
    confirm_booking,
    check_in_booking,
    check_out_booking,
    change_dates,
    update_booking,
    assign_booking_responsible,
    recalculate_booking_cost,
    expire_unpaid_bookings,
    pay_booking,
)

from app.queries.rooms import (
    find_available_rooms,
    find_available_rooms_for_group,
)
from app.queries.bookings import list_bookings
from app.queries.employees import get_booking_responsible_candidates


router = APIRouter(prefix="/bookings", tags=["Бронирования"])


@router.get("/available", response_model=list[AvailableRoomResponse])
def available_rooms(
    check_in: datetime, check_out: datetime,
    guests_count: int = Query(ge=1),
    hotel_id: int | None = None, wishes: str | None = None,
    db: Session = Depends(get_db),
):
    if check_out <= check_in:
        raise InvalidDateRangeException()

    expire_unpaid_bookings(db)

    return find_available_rooms(db, check_in, check_out, guests_count, hotel_id, wishes)


@router.get(
    "/available-for-group",
    response_model=list[AvailableRoomResponse],
)
def available_rooms_for_group(
    check_in: datetime,
    check_out: datetime,
    hotel_id: int | None = None,
    wishes: str | None = None,
    db: Session = Depends(get_db),
):
    if check_out <= check_in:
        raise InvalidDateRangeException()

    expire_unpaid_bookings(db)

    return find_available_rooms_for_group(
        db,
        check_in,
        check_out,
        hotel_id,
        wishes,
    )


@router.get("", response_model=list[BookingListItem])
def index(
    filter: BookingFilter = Depends(),
    db: Session = Depends(get_db),
    current_employee=Depends(require_permission("bookings.read")),
):
    return list_bookings(db, **filter.model_dump())



@router.post("", response_model=BookingResponse, status_code=status.HTTP_201_CREATED)
def create(
    payload: BookingCreate,
    db: Session = Depends(get_db),
    current_employee=Depends(require_optional_permission("bookings.create")),
):
    # Публичное бронирование: нельзя указывать ID существующего гостя
    if current_employee is None and payload.guest_id is not None:
        from fastapi import HTTPException

        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Для публичного бронирования необходимо указать данные гостя",
        )

    cmd = CreateBooking(
        guest_id=payload.guest_id,
        room_ids=payload.room_ids,
        check_in=datetime.combine(payload.check_in, datetime.min.time()),
        check_out=datetime.combine(payload.check_out, datetime.min.time()),
        guests_count=payload.guests_count,
        created_by_id=current_employee.id if current_employee else None,
    )

    guest_cmd = GuestCreate(**payload.guest.model_dump()) if payload.guest else None

    result = create_booking(db, cmd, guest_cmd=guest_cmd)
    return get_booking(db, result["id"])


@router.get("/{booking_id}", response_model=BookingResponse)
def show(
    booking_id: int,
    db: Session = Depends(get_db),
    current_employee=Depends(require_permission("bookings.read")),
):
    return get_booking(db, booking_id)


@router.post("/{booking_id}/confirm", status_code=status.HTTP_204_NO_CONTENT)
def confirm(
    booking_id: int,
    db: Session = Depends(get_db),
    current_employee=Depends(require_permission("bookings.update")),
):
    confirm_booking(db, booking_id)

@router.post("/{booking_id}/pay")
def pay(booking_id: int, db: Session = Depends(get_db)):
    return pay_booking(db, booking_id)

@router.post("/{booking_id}/check-in", status_code=status.HTTP_204_NO_CONTENT)
def check_in(
    booking_id: int,
    db: Session = Depends(get_db),
    current_employee=Depends(require_permission("bookings.checkin")),
):
    check_in_booking(db, booking_id)


@router.post("/{booking_id}/check-out")
def check_out(
    booking_id: int,
    db: Session = Depends(get_db),
    current_employee=Depends(require_permission("bookings.checkout")),
):
    return check_out_booking(db, booking_id)


@router.put("/{booking_id}/dates", status_code=status.HTTP_204_NO_CONTENT)
def update_dates(
    booking_id: int,
    payload: BookingUpdateDates,
    db: Session = Depends(get_db),
    current_employee=Depends(require_permission("bookings.update")),
):
    change_dates(
        db,
        booking_id,
        datetime.combine(payload.check_in, datetime.min.time()),
        datetime.combine(payload.check_out, datetime.min.time()),
    )


@router.post("/{booking_id}/cancel", status_code=status.HTTP_204_NO_CONTENT)
def cancel(
    booking_id: int,
    db: Session = Depends(get_db),
    current_employee=Depends(require_permission("bookings.update")),
):
    cancel_booking(db, booking_id)


@router.put("/{booking_id}", response_model=BookingResponse)
def update(
    booking_id: int,
    payload: BookingUpdate,
    db: Session = Depends(get_db),
    current_employee=Depends(require_permission("bookings.update")),
):
    cmd = UpdateBooking(
        check_in=datetime.combine(payload.check_in, datetime.min.time()) if payload.check_in else None,
        check_out=datetime.combine(payload.check_out, datetime.min.time()) if payload.check_out else None,
        guests_count=payload.guests_count,
        room_id=payload.room_id,
    )
    update_booking(db, booking_id, cmd)
    return get_booking(db, booking_id)

@router.get(
    "/{booking_id}/responsible-candidates",
    response_model=list[ResponsibleCandidate],
)
def responsible_candidates(
    booking_id: int,
    db: Session = Depends(get_db),
    current_employee=Depends(require_permission("employees.assign")),
):
    return get_booking_responsible_candidates(db, booking_id)


@router.patch(
    "/{booking_id}/responsible",
    status_code=status.HTTP_204_NO_CONTENT,
)
def assign_responsible(
    booking_id: int,
    payload: BookingResponsibleUpdate,
    db: Session = Depends(get_db),
    current_employee=Depends(require_permission("employees.assign")),
):
    assign_booking_responsible(
        db,
        booking_id,
        payload.responsible_id,
    )


@router.post("/{booking_id}/recalculate")
def recalculate(
    booking_id: int,
    db: Session = Depends(get_db),
    current_employee=Depends(require_permission("bookings.update")),
):
    return recalculate_booking_cost(db, booking_id)
