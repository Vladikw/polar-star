import uuid
from datetime import datetime
 
from pydantic import BaseModel, Field, model_validator
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.domain.pricing import calc_cost
from app.queries.rooms import is_room_free

from app.core.exceptions import (
    GuestNotFoundException,
    ConsentRequiredException,
    RoomNotFoundException,
    CapacityExceededException,
    RoomNotAvailableException,
    BookingNotFoundException,
    BookingAlreadyCancelledException,
    ConflictException,  
)


class CreateBooking(BaseModel):
    guest_id: int
    room_id: int
    check_in: datetime
    check_out: datetime
    guests_count: int = Field(gt=0)
    created_by_id: int | None = None

    @model_validator(mode="after")
    def check_dates(self):
        if self.check_out <= self.check_in:
            raise ValueError("Дата выезда должна быть позже даты заезда")
        return self


def create_booking(db: Session, cmd: CreateBooking) -> dict:
    guest = db.execute(
        text("SELECT consent_pd FROM guests WHERE id = :guest_id"),
        {"guest_id": cmd.guest_id},
    ).mappings().first()
    if guest is None:
        raise GuestNotFoundException()
    if not guest["consent_pd"]:
        raise ConsentRequiredException()

    room = db.execute(
        text("""
            SELECT r.id, rt.capacity, rt.base_rate, rt.season_coeff
            FROM rooms r
            JOIN room_types rt ON rt.id = r.room_type_id
            WHERE r.id = :room_id
            FOR UPDATE OF r
        """),
        {"room_id": cmd.room_id},
    ).mappings().first()
    if room is None:
        raise RoomNotFoundException()
    if cmd.guests_count > room["capacity"]:
        raise CapacityExceededException()
         
    if not is_room_free(db, cmd.room_id, cmd.check_in, cmd.check_out):
        raise RoomNotAvailableException(cmd.room_id)

    total_cost = calc_cost(
        room["base_rate"], room["season_coeff"], cmd.check_in, cmd.check_out
    )
    number = f"BR-{datetime.now():%Y%m%d}-{uuid.uuid4().hex[:6].upper()}"

    booking_id = db.execute(
        text("""
            INSERT INTO bookings
                (guest_id, created_by_id, status_id, source_id, number,
                 check_in, check_out, guests_count, total_cost)
            VALUES
                (:guest_id, :created_by_id,
                 (SELECT id FROM booking_statuses WHERE title = 'Создано'),
                 (SELECT id FROM booking_sources WHERE title = 'Администратор'),
                 :number, :check_in, :check_out, :guests_count, :total_cost)
            RETURNING id
        """),
        {
            "guest_id": cmd.guest_id,
            "created_by_id": cmd.created_by_id,
            "number": number,
            "check_in": cmd.check_in,
            "check_out": cmd.check_out,
            "guests_count": cmd.guests_count,
            "total_cost": total_cost,
        },
    ).scalar_one()

    db.execute(
        text("""
            INSERT INTO booking_rooms (booking_id, room_id, cost)
            VALUES (:booking_id, :room_id, :cost)
        """),
        {"booking_id": booking_id, "room_id": cmd.room_id, "cost": total_cost},
    )

    db.execute(
        text("""
            INSERT INTO event_logs
                (employee_id, action_type, object_type, object_id, new_value)
            VALUES
                (:employee_id, 'Создание', 'booking', :object_id, :new_value)
        """),
        {
            "employee_id": cmd.created_by_id,
            "object_id": booking_id,
            "new_value": number,
        },
    )

    db.commit()
    return {"id": booking_id, "number": number, "total_cost": total_cost}

def get_booking(db: Session, booking_id: int) -> dict:
    row = db.execute(
        text("""
            SELECT b.id, b.number, b.guest_id,
                   br.room_id,
                   b.check_in, b.check_out, b.guests_count, b.total_cost,
                   bs.title AS status
            FROM bookings b
            JOIN booking_statuses bs ON bs.id = b.status_id
            JOIN booking_rooms br ON br.booking_id = b.id
            WHERE b.id = :id
        """),
        {"id": booking_id},
    ).mappings().first()
    if row is None:
        raise BookingNotFoundException()
    return dict(row)


def cancel_booking(db: Session, booking_id: int) -> None:
    row = db.execute(text("""
        SELECT bs.title AS status
        FROM bookings b
        JOIN booking_statuses bs ON bs.id = b.status_id
        WHERE b.id = :id
    """), {"id": booking_id}).mappings().first()

    if row is None:
        raise BookingNotFoundException()

    if row["status"] == "Отменено":
        raise BookingAlreadyCancelledException()

    if row["status"] in ("Исполняется", "Завершено"):
        raise ConflictException(
            f"Нельзя отменить бронь в статусе «{row['status']}»"
        )

    db.execute(text("""
        UPDATE bookings
        SET status_id = (SELECT id FROM booking_statuses WHERE title = 'Отменено')
        WHERE id = :id
    """), {"id": booking_id})

    db.execute(text("""
        INSERT INTO event_logs (employee_id, action_type, object_type, object_id)
        VALUES (NULL, 'Отмена', 'booking', :id)
    """), {"id": booking_id})

    db.commit()


def confirm_booking(db: Session, booking_id: int) -> None:
    row = db.execute(text("""
        SELECT bs.title AS status FROM bookings b
        JOIN booking_statuses bs ON bs.id = b.status_id
        WHERE b.id = :id
    """), {"id": booking_id}).mappings().first()
    if row is None:
        raise BookingNotFoundException()
    if row["status"] != "Создано":
        raise ConflictException(f"Нельзя подтвердить бронь в статусе «{row['status']}»")
    db.execute(text("""
        UPDATE bookings SET status_id = (SELECT id FROM booking_statuses WHERE title='Подтверждено')
        WHERE id=:id
    """), {"id": booking_id})
    db.commit()


def check_in_booking(db: Session, booking_id: int) -> None:
    res = db.execute(text("""
        UPDATE bookings SET status_id = (SELECT id FROM booking_statuses WHERE title='Исполняется')
        WHERE id=:id AND status_id = (SELECT id FROM booking_statuses WHERE title='Подтверждено')
        RETURNING id
    """), {"id": booking_id}).first()
    if res is None:
        raise BookingNotFoundException()
    db.execute(text("UPDATE booking_rooms SET actual_in=NOW() WHERE booking_id=:id"), {"id": booking_id})
    db.commit()


def check_out_booking(db: Session, booking_id: int) -> None:
    res = db.execute(text("""
        UPDATE bookings SET status_id = (SELECT id FROM booking_statuses WHERE title='Завершено')
        WHERE id=:id AND status_id = (SELECT id FROM booking_statuses WHERE title='Исполняется')
        RETURNING id
    """), {"id": booking_id}).first()
    if res is None:
        raise BookingNotFoundException()
    db.execute(text("UPDATE booking_rooms SET actual_out=NOW() WHERE booking_id=:id"), {"id": booking_id})
    db.commit()


def change_dates(db: Session, booking_id: int, check_in: datetime, check_out: datetime) -> None:
    booking = db.execute(text("""
        SELECT b.check_in, b.check_out, br.room_id,
               rt.base_rate, rt.season_coeff, bs.title AS status
        FROM bookings b
        JOIN booking_statuses bs ON bs.id = b.status_id
        JOIN booking_rooms br ON br.booking_id=b.id
        JOIN rooms r ON r.id=br.room_id
        JOIN room_types rt ON rt.id=r.room_type_id
        WHERE b.id=:id
    """), {"id": booking_id}).mappings().first()
    if booking is None:
        raise BookingNotFoundException()
    if booking["status"] in ("Завершено", "Отменено"):
        raise ConflictException(f"Нельзя изменить даты брони в статусе «{booking['status']}»")
  
    busy = db.execute(text("""
        SELECT 1 FROM booking_rooms br
        JOIN bookings b ON b.id=br.booking_id
        JOIN booking_statuses bs ON bs.id=b.status_id
        WHERE br.room_id=:room_id AND br.booking_id<>:id AND bs.title<>'Отменено'
          AND b.check_in < :check_out AND b.check_out > :check_in
        LIMIT 1
    """), {"room_id": booking["room_id"], "id": booking_id,
           "check_in": check_in, "check_out": check_out}).first()
    if busy:
        raise RoomNotAvailableException(booking["room_id"])

    total = calc_cost(booking["base_rate"], booking["season_coeff"], check_in, check_out)
    db.execute(text("UPDATE bookings SET check_in=:ci, check_out=:co, total_cost=:t WHERE id=:id"),
               {"ci": check_in, "co": check_out, "t": total, "id": booking_id})
    db.execute(text("UPDATE booking_rooms SET cost=:t WHERE booking_id=:id"),
               {"t": total, "id": booking_id})
    db.commit()