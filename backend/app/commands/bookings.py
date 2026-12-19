import uuid
from datetime import datetime 
 
from pydantic import BaseModel, Field, model_validator
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.domain.pricing import calc_cost
from app.queries.rooms import is_room_free
from app.api.schemas.guest import GuestCreate

from app.core.exceptions import (
    GuestNotFoundException,
    ConsentRequiredException,
    RoomNotFoundException,
    CapacityExceededException,
    RoomNotAvailableException,
    BookingNotFoundException,
    BookingAlreadyCancelledException,
    ConflictException,
    EmployeeNotFoundException,
)
 
class CreateBooking(BaseModel):
    guest_id: int | None = None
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
        

class UpdateBooking(BaseModel):
    check_in: datetime | None = None
    check_out: datetime | None = None
    guests_count: int | None = Field(default=None, ge=1)
    room_id: int | None = Field(default=None, gt=0)

    @model_validator(mode="after")
    def check_dates(self):
        if self.check_in and self.check_out and self.check_out <= self.check_in:
            raise ValueError("Дата выезда должна быть позже даты заезда")
        if (self.check_in is None) != (self.check_out is None):
            raise ValueError("Укажите обе даты: check_in и check_out")
        return self


def create_booking(db: Session, cmd: CreateBooking, guest_cmd: "GuestCreate | None" = None) -> dict:
    if guest_cmd is not None:
        if not guest_cmd.consent_pd:
            raise ConsentRequiredException()
        guest_row = db.execute(text("""
            INSERT INTO guests
                (last_name, first_name, middle_name, phone, email, consent_pd, consent_date)
            VALUES
                (:last_name, :first_name, :middle_name, :phone, :email,
                 :consent_pd,
                 CASE WHEN CAST(:consent_pd AS BOOLEAN) THEN CURRENT_TIMESTAMP END)
            RETURNING id
        """), guest_cmd.model_dump()).mappings().one()
        guest_id = guest_row["id"]
    else:
        guest_id = cmd.guest_id
        guest = db.execute(
            text("SELECT consent_pd FROM guests WHERE id = :guest_id"),
            {"guest_id": guest_id},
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
            "guest_id": guest_id,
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

    # Журнал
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
            SELECT
                b.id,
                b.number,

                b.guest_id,
                g.last_name AS guest_last_name,
                g.first_name AS guest_first_name,
                g.middle_name AS guest_middle_name,
                g.phone AS guest_phone,
                g.email AS guest_email,

                h.id AS hotel_id,
                h.name AS hotel_name,
                h.address AS hotel_address,

                br.room_id,
                r.number AS room_number,

                b.check_in,
                b.check_out,
                b.guests_count,
                b.total_cost,
                b.created_at,

                bs.title AS status,
                src.title AS booking_source,
                resp.last_name || ' ' || resp.first_name AS responsible_name,
                b.responsible_id
                

            FROM bookings b
            JOIN guests g ON g.id = b.guest_id
            JOIN booking_statuses bs ON bs.id = b.status_id
            JOIN booking_sources src ON src.id = b.source_id
            JOIN booking_rooms br ON br.booking_id = b.id
            JOIN rooms r ON r.id = br.room_id
            JOIN hotels h ON h.id = r.hotel_id
            LEFT JOIN employees resp ON resp.id = b.responsible_id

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
    row = db.execute(text("""
        SELECT bs.title AS status FROM bookings b
        JOIN booking_statuses bs ON bs.id = b.status_id
        WHERE b.id = :id
    """), {"id": booking_id}).mappings().first()
    if row is None:
        raise BookingNotFoundException()
    if row["status"] != "Подтверждено":
        raise ConflictException(f"Нельзя заселить бронь в статусе «{row['status']}»")

    db.execute(text("""
        UPDATE bookings SET status_id = (SELECT id FROM booking_statuses WHERE title='Исполняется')
        WHERE id=:id
    """), {"id": booking_id})

    db.execute(text("""
        UPDATE booking_rooms SET actual_in = NOW() WHERE booking_id = :id
    """), {"id": booking_id})

    db.execute(text("""
        UPDATE rooms SET status_id = (SELECT id FROM room_statuses WHERE title='Занят')
        WHERE id IN (SELECT room_id FROM booking_rooms WHERE booking_id = :id)
    """), {"id": booking_id})

    db.commit()



def check_out_booking(db: Session, booking_id: int) -> None:
    row = db.execute(text("""
        SELECT bs.title AS status FROM bookings b
        JOIN booking_statuses bs ON bs.id = b.status_id
        WHERE b.id = :id
    """), {"id": booking_id}).mappings().first()
    if row is None:
        raise BookingNotFoundException()
    if row["status"] != "Исполняется":
        raise ConflictException(f"Нельзя выселить бронь в статусе «{row['status']}»")

    db.execute(text("""
        UPDATE bookings SET status_id = (SELECT id FROM booking_statuses WHERE title='Завершено')
        WHERE id=:id
    """), {"id": booking_id})

    db.execute(text("""
        UPDATE booking_rooms SET actual_out = NOW() WHERE booking_id = :id
    """), {"id": booking_id})

    db.execute(text("""
        UPDATE rooms SET status_id = (SELECT id FROM room_statuses WHERE title='Требует уборки')
        WHERE id IN (SELECT room_id FROM booking_rooms WHERE booking_id = :id)
    """), {"id": booking_id})

    db.commit()
 

def update_booking(db: Session, booking_id: int, cmd: "UpdateBooking") -> None:
    booking = db.execute(text("""
        SELECT b.check_in, b.check_out, b.guests_count,
               br.room_id, rt.capacity, rt.base_rate, rt.season_coeff,
               bs.title AS status
        FROM bookings b
        JOIN booking_statuses bs ON bs.id = b.status_id
        JOIN booking_rooms br ON br.booking_id = b.id
        JOIN rooms r ON r.id = br.room_id
        JOIN room_types rt ON rt.id = r.room_type_id
        WHERE b.id = :id
    """), {"id": booking_id}).mappings().first()

    if booking is None:
        raise BookingNotFoundException()

    new_check_in  = cmd.check_in  or booking["check_in"]
    new_check_out = cmd.check_out or booking["check_out"]
    new_guests    = cmd.guests_count if cmd.guests_count is not None else booking["guests_count"]
    new_room_id   = cmd.room_id or booking["room_id"]


    if booking["status"] in ("Завершено", "Отменено"):
        raise ConflictException(f"Нельзя изменить бронь в статусе «{booking['status']}»")
     
    if booking["status"] == "Исполняется" and new_check_out <= datetime.now():
        raise ConflictException("Нельзя продлить бронь на прошедшие даты")

    if booking["status"] == "Исполняется" and new_room_id != booking["room_id"]:
        raise ConflictException("Для смены номера при заселённой брони используйте перенос")
 

    # Проверка вместимости (если меняется номер или число гостей)
    room = db.execute(text("""
        SELECT rt.capacity, rt.base_rate, rt.season_coeff
        FROM rooms r
        JOIN room_types rt ON rt.id = r.room_type_id
        WHERE r.id = :room_id
    """), {"room_id": new_room_id}).mappings().first()
    if room is None:
        raise RoomNotFoundException()
    if new_guests > room["capacity"]:
        raise CapacityExceededException()

    # Проверка доступности если меняются даты или номер
    dates_changed = new_check_in != booking["check_in"] or new_check_out != booking["check_out"]
    room_changed  = new_room_id != booking["room_id"]
    if dates_changed or room_changed:
        busy = db.execute(text("""
            SELECT 1 FROM booking_rooms br
            JOIN bookings b ON b.id = br.booking_id
            JOIN booking_statuses bs ON bs.id = b.status_id
            WHERE br.room_id = :room_id
              AND br.booking_id <> :id
              AND bs.title <> 'Отменено'
              AND b.check_in < :check_out
              AND b.check_out > :check_in
            LIMIT 1
        """), {"room_id": new_room_id, "id": booking_id,
               "check_in": new_check_in, "check_out": new_check_out}).first()
        if busy:
            raise RoomNotAvailableException(new_room_id)

    total = calc_cost(room["base_rate"], room["season_coeff"], new_check_in, new_check_out)

    db.execute(text("""
        UPDATE bookings
        SET check_in = :ci, check_out = :co, guests_count = :gc, total_cost = :t
        WHERE id = :id
    """), {"ci": new_check_in, "co": new_check_out,
           "gc": new_guests, "t": total, "id": booking_id})

    db.execute(text("""
        UPDATE booking_rooms SET room_id = :room_id, cost = :t WHERE booking_id = :id
    """), {"room_id": new_room_id, "t": total, "id": booking_id})

    # Журнал  
    old_value = f"room={booking['room_id']}, in={booking['check_in']}, out={booking['check_out']}, guests={booking['guests_count']}"
    new_value = f"room={new_room_id}, in={new_check_in}, out={new_check_out}, guests={new_guests}"
    db.execute(text("""
        INSERT INTO event_logs (employee_id, action_type, object_type, object_id, old_value, new_value)
        VALUES (NULL, 'Изменение', 'booking', :id, :old_value, :new_value)
    """), {"id": booking_id, "old_value": old_value, "new_value": new_value})

    db.commit()


def change_dates(db: Session, booking_id: int, check_in: datetime, check_out: datetime) -> None:
    update_booking(db, booking_id, UpdateBooking(check_in=check_in, check_out=check_out))


def assign_booking_responsible(
    db: Session,
    booking_id: int,
    responsible_id: int | None,
) -> None:

    booking = db.execute(
        text("""
            SELECT
                b.responsible_id,
                h.id AS hotel_id
            FROM bookings b
            JOIN booking_rooms br ON br.booking_id = b.id
            JOIN rooms r ON r.id = br.room_id
            JOIN hotels h ON h.id = r.hotel_id
            WHERE b.id = :booking_id
            LIMIT 1
            FOR UPDATE OF b
        """),
        {"booking_id": booking_id},
    ).mappings().first()

    if booking is None:
        raise BookingNotFoundException()

    if responsible_id is not None:
        employee = db.execute(
            text("""
                SELECT id
                FROM employees
                WHERE id = :responsible_id
                  AND is_blocked = false
                  AND (
                      hotel_id = :hotel_id
                      OR hotel_id IS NULL
                  )
            """),
            {
                "responsible_id": responsible_id,
                "hotel_id": booking["hotel_id"],
            },
        ).mappings().first()

        if employee is None:
            raise EmployeeNotFoundException()

    old_responsible_id = booking["responsible_id"]

    db.execute(
        text("""
            UPDATE bookings
            SET responsible_id = :responsible_id
            WHERE id = :booking_id
        """),
        {
            "responsible_id": responsible_id,
            "booking_id": booking_id,
        },
    )

    db.execute(
        text("""
            INSERT INTO event_logs
                (employee_id, action_type, object_type, object_id,
                 old_value, new_value)
            VALUES
                (NULL, 'Назначение ответственного', 'booking', :booking_id,
                 :old_value, :new_value)
        """),
        {
            "booking_id": booking_id,
            "old_value": (
                str(old_responsible_id)
                if old_responsible_id is not None else None
            ),
            "new_value": (
                str(responsible_id)
                if responsible_id is not None else None
            ),
        },
    )

    db.commit()

