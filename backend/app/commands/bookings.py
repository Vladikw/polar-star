import random
import uuid
from datetime import datetime
from app.core.config import NOTIFY_EMAIL
from app.services.email_service import (
    send_booking_confirmation,
    send_transfer_notification,
)
from pydantic import BaseModel, Field, model_validator
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.domain.pricing import calc_cost
from app.queries.rooms import is_room_free
from app.api.schemas.guest import GuestCreate
from app.core.reference_data import references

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

def expire_unpaid_bookings(db: Session) -> None:
    expired_ids = db.execute(text("""
        UPDATE bookings
        SET status_id = (
            SELECT id
            FROM booking_statuses
            WHERE title = 'Отменено'
        )
        WHERE status_id = (
            SELECT id
            FROM booking_statuses
            WHERE title = 'Создано'
        )
          AND created_at <= NOW() - INTERVAL '15 minutes'
        RETURNING id
    """)).scalars().all()

    for booking_id in expired_ids:
        db.execute(text("""
            INSERT INTO event_logs (
                employee_id, action_type, object_type, object_id,
                old_value, new_value
            )
            VALUES (
                NULL, 'Отмена', 'booking', :id,
                'Создано', 'Отменено'
            )
        """), {"id": booking_id})

    if expired_ids:
        db.commit()


class CreateBooking(BaseModel):
    guest_id: int | None = None
    room_ids: list[int] = Field(min_length=1)
    check_in: datetime
    check_out: datetime
    guests_count: int = Field(gt=0)
    created_by_id: int | None = None

    @model_validator(mode="after")
    def check_dates(self):
        if self.check_out <= self.check_in:
            raise ValueError("Дата выезда должна быть позже даты заезда")

        if len(self.room_ids) != len(set(self.room_ids)):
            raise ValueError("Нельзя выбрать один номер несколько раз")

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


def create_booking(
    db: Session,
    cmd: CreateBooking,
    guest_cmd: "GuestCreate | None" = None,
) -> dict:

    expire_unpaid_bookings(db)

    # 1. Проверяем или создаём гостя
    if guest_cmd is not None:
        if not guest_cmd.consent_pd:
            raise ConsentRequiredException()

        guest_row = db.execute(text("""
            INSERT INTO guests
                (last_name, first_name, middle_name, phone, email,
                 consent_pd, consent_date)
            VALUES
                (:last_name, :first_name, :middle_name, :phone, :email,
                 :consent_pd,
                 CASE WHEN CAST(:consent_pd AS BOOLEAN)
                      THEN CURRENT_TIMESTAMP END)
            RETURNING id
        """), guest_cmd.model_dump()).mappings().one()

        guest_id = guest_row["id"]

    else:
        guest_id = cmd.guest_id

        guest = db.execute(text("""
            SELECT consent_pd
            FROM guests
            WHERE id = :guest_id
        """), {"guest_id": guest_id}).mappings().first()

        if guest is None:
            raise GuestNotFoundException()

        if not guest["consent_pd"]:
            raise ConsentRequiredException()

    # 2. Блокируем все выбранные номера.
    # Сортировка нужна для уменьшения риска взаимных блокировок.
    room_ids = sorted(cmd.room_ids)

    from sqlalchemy import bindparam

    rooms = db.execute(
        text("""
            SELECT r.id, rt.capacity, rt.base_rate, rt.season_coeff
            FROM rooms r
            JOIN room_types rt ON rt.id = r.room_type_id
            WHERE r.id IN :room_ids
            ORDER BY r.id
            FOR UPDATE OF r
        """).bindparams(bindparam("room_ids", expanding=True)),
        {"room_ids": room_ids},
    ).mappings().all()

    # 3. Проверяем, что все номера существуют
    if len(rooms) != len(room_ids):
        raise RoomNotFoundException()

    # 4. Проверяем общую вместимость выбранных номеров
    total_capacity = sum(room["capacity"] for room in rooms)

    if cmd.guests_count > total_capacity:
        raise CapacityExceededException()

    # 5. Проверяем доступность каждого номера
    for room_id in room_ids:
        if not is_room_free(
            db, room_id, cmd.check_in, cmd.check_out
        ):
            raise RoomNotAvailableException(room_id)

    # 6. Рассчитываем стоимость каждого номера
    from decimal import Decimal

    room_costs = []
    total_cost = Decimal("0.00")

    for room in rooms:
        cost = calc_cost(
            room["base_rate"],
            room["season_coeff"],
            cmd.check_in,
            cmd.check_out,
        )

        room_costs.append({
            "room_id": room["id"],
            "cost": cost,
        })

        total_cost += cost

    # 7. Создаём одно бронирование
    number = (
        f"BR-{datetime.now():%Y%m%d}-"
        f"{uuid.uuid4().hex[:6].upper()}"
    )

    booking_id = db.execute(text("""
        INSERT INTO bookings
            (guest_id, created_by_id, status_id, source_id,
             number, check_in, check_out, guests_count, total_cost)
        VALUES
            (:guest_id, :created_by_id, :status_id, :source_id,
             :number, :check_in, :check_out, :guests_count, :total_cost)
        RETURNING id
    """), {
        "guest_id": guest_id,
        "created_by_id": cmd.created_by_id,
        "status_id": references.booking_statuses["created"],
        "source_id": references.booking_sources["admin"],
        "number": number,
        "check_in": cmd.check_in,
        "check_out": cmd.check_out,
        "guests_count": cmd.guests_count,
        "total_cost": total_cost,
    }).scalar_one()

    # 8. Добавляем все номера в одно бронирование
    for item in room_costs:
        db.execute(text("""
            INSERT INTO booking_rooms
                (booking_id, room_id, cost, check_in, check_out)
            VALUES
                (:booking_id, :room_id, :cost, :check_in, :check_out)
        """), {
            "booking_id": booking_id,
            "room_id": item["room_id"],
            "cost": item["cost"],
            "check_in": cmd.check_in,
            "check_out": cmd.check_out,
        })

    # 9. Записываем действие в журнал
    db.execute(text("""
        INSERT INTO event_logs
            (employee_id, action_type, object_type,
             object_id, new_value)
        VALUES
            (:employee_id, 'Создание', 'booking',
             :object_id, :new_value)
    """), {
        "employee_id": cmd.created_by_id,
        "object_id": booking_id,
        "new_value": number,
    })

    # 10. Сохраняем всю операцию одной транзакцией
    db.commit()

    return {
        "id": booking_id,
        "number": number,
        "total_cost": total_cost,
    }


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

                (ARRAY_AGG(h.id ORDER BY br.room_id))[1] AS hotel_id,
                (ARRAY_AGG(h.name ORDER BY br.room_id))[1] AS hotel_name,
                (ARRAY_AGG(h.address ORDER BY br.room_id))[1] AS hotel_address,

                ARRAY_AGG(br.room_id ORDER BY br.room_id) AS room_ids,
                ARRAY_AGG(r.number ORDER BY br.room_id) AS room_numbers,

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
            GROUP BY b.id, g.id, bs.id, src.id, resp.id
        """),
        {"id": booking_id},
    ).mappings().first()

    if row is None:
        raise BookingNotFoundException()

    return dict(row)


def cancel_booking(db: Session, booking_id: int) -> None:
    row = db.execute(text("""
        SELECT b.status_id, bs.title AS status
        FROM bookings b
        JOIN booking_statuses bs ON bs.id = b.status_id
        WHERE b.id = :id
    """), {"id": booking_id}).mappings().first()

    if row is None:
        raise BookingNotFoundException()

    if row["status_id"] == references.booking_statuses["cancelled"]:
        raise BookingAlreadyCancelledException()

    if row["status_id"] in (
        references.booking_statuses["in_progress"],
        references.booking_statuses["completed"],
    ):
        raise ConflictException(
            f"Нельзя отменить бронь в статусе «{row['status']}»"
        )

    db.execute(text("""
        UPDATE bookings
        SET status_id = :status_id
        WHERE id = :id
    """), {
        "id": booking_id,
        "status_id": references.booking_statuses["cancelled"],
    })

    db.execute(text("""
        INSERT INTO event_logs (employee_id, action_type, object_type, object_id)
        VALUES (NULL, 'Отмена', 'booking', :id)
    """), {"id": booking_id})

    db.commit()


def confirm_booking(db: Session, booking_id: int) -> None:
    row = db.execute(text("""
        SELECT b.status_id, bs.title AS status
        FROM bookings b
        JOIN booking_statuses bs ON bs.id = b.status_id
        WHERE b.id = :id
    """), {"id": booking_id}).mappings().first()

    if row is None:
        raise BookingNotFoundException()

    if row["status_id"] != references.booking_statuses["created"]:
        raise ConflictException(
            f"Нельзя подтвердить бронь в статусе «{row['status']}»"
        )

    db.execute(text("""
        UPDATE bookings
        SET status_id = :status_id
        WHERE id = :id
    """), {
        "id": booking_id,
        "status_id": references.booking_statuses["confirmed"],
    })

    db.execute(text("""
        INSERT INTO event_logs (
            employee_id, action_type, object_type, object_id,
            old_value, new_value
        )
        VALUES (
            NULL, 'Подтверждение', 'booking', :id,
            'Создано', 'Подтверждено'
        )
    """), {"id": booking_id})

    db.commit()


def pay_booking(db: Session, booking_id: int) -> dict:
    # 1. Получаем бронирование и блокируем его на время операции
    row = db.execute(text("""
        SELECT
            bs.title AS status,
            b.created_at,
            b.created_at <= NOW() - INTERVAL '15 minutes' AS expired
        FROM bookings b
        JOIN booking_statuses bs ON bs.id = b.status_id
        WHERE b.id = :id
        FOR UPDATE OF b
    """), {"id": booking_id}).mappings().first()

    if row is None:
        raise BookingNotFoundException()

    if row["status"] != "Создано":
        if row["status"] == "Отменено" and row["expired"]:
            db.commit()
            return {"success": False, "expired": True}

        raise ConflictException(
            f"Нельзя оплатить бронь в статусе «{row['status']}»"
        )
    
    # 2. Проверяем, не истекли ли 15 минут
    if row["expired"]:
        db.execute(text("""
            UPDATE bookings
            SET status_id = (
                SELECT id FROM booking_statuses
                WHERE title = 'Отменено'
            )
            WHERE id = :id
        """), {"id": booking_id})

        db.execute(text("""
            INSERT INTO event_logs (
                employee_id, action_type, object_type, object_id
            )
            VALUES (NULL, 'Отмена', 'booking', :id)
        """), {"id": booking_id})

        db.commit()

        return {"success": False, "expired": True}

    # 3. Случайно определяем результат оплаты
    operation_id = f"OP-{uuid.uuid4().hex[:12].upper()}"
    if random.random() < 0.7:
        # Оплата успешна
        db.execute(text("""
            UPDATE bookings
            SET status_id = (
                SELECT id FROM booking_statuses
                WHERE title = 'Подтверждено'
            )
            WHERE id = :id
        """), {"id": booking_id})

        db.execute(text("""
            INSERT INTO payments (booking_id, status_id, amount, operation_id, paid_at)
            SELECT b.id,
                   (SELECT id FROM payment_statuses WHERE title = 'Оплачен'),
                   b.total_cost,
                   :operation_id,
                   NOW()
            FROM bookings b
            WHERE b.id = :id
        """), {"id": booking_id, "operation_id": operation_id})

        db.execute(text("""
            INSERT INTO event_logs (
                employee_id, action_type, object_type, object_id,
                old_value, new_value
            )
            VALUES (
                NULL, 'Оплата', 'booking', :id,
                'Создано', 'Подтверждено'
            )
        """), {"id": booking_id})

        db.commit()

        # Письмо-подтверждение после успешной оплаты
        booking = get_booking(db, booking_id)
        try:
            send_booking_confirmation(booking)
        except Exception as exc:
            print(f"[email] Не удалось отправить письмо по брони {booking_id}: {exc}")

        return {"success": True, "expired": False, "operation_id": operation_id}

    # Оплата не прошла - бронь остается созданной
    db.execute(text("""
        INSERT INTO payments (booking_id, status_id, amount, operation_id)
        SELECT b.id,
               (SELECT id FROM payment_statuses WHERE title = 'Отклонен'),
               b.total_cost,
               :operation_id
        FROM bookings b
        WHERE b.id = :id
    """), {"id": booking_id, "operation_id": operation_id})
    db.commit()

    return {"success": False, "expired": False, "operation_id": operation_id}


def check_in_booking(db: Session, booking_id: int) -> None:
    # 1. Проверяем бронирование
    row = db.execute(text("""
        SELECT b.status_id, bs.title AS status
        FROM bookings b
        JOIN booking_statuses bs ON bs.id = b.status_id
        WHERE b.id = :id
        FOR UPDATE OF b
    """), {"id": booking_id}).mappings().first()

    if row is None:
        raise BookingNotFoundException()

    if row["status_id"] != references.booking_statuses["confirmed"]:
        raise ConflictException(
            f"Нельзя заселить бронь в статусе «{row['status']}»"
        )

    # 2. Проверяем готовность номеров
    rooms = db.execute(text("""
        SELECT r.id, r.number, rs.title AS status
        FROM booking_rooms br
        JOIN rooms r ON r.id = br.room_id
        JOIN room_statuses rs ON rs.id = r.status_id
        WHERE br.booking_id = :id
        FOR UPDATE OF r
    """), {"id": booking_id}).mappings().all()

    for room in rooms:
        if room["status"] not in ("Свободен", "Требует уборки"):
            raise ConflictException(
                f"Номер {room['number']} недоступен. "
                f"Текущий статус: {room['status']}"
            )

    # 3. Меняем статус бронирования
    db.execute(text("""
        UPDATE bookings
        SET status_id = :status_id
        WHERE id = :id
    """), {
        "id": booking_id,
        "status_id": references.booking_statuses["in_progress"],
    })

    # 4. Записываем время заселения
    db.execute(text("""
        UPDATE booking_rooms
        SET actual_in = NOW()
        WHERE booking_id = :id
    """), {"id": booking_id})

    # 5. Меняем статус номеров
    db.execute(text("""
        UPDATE rooms
        SET status_id = (
            SELECT id FROM room_statuses
            WHERE title = 'Занят'
        )
        WHERE id IN (
            SELECT room_id
            FROM booking_rooms
            WHERE booking_id = :id
        )
    """), {"id": booking_id})

    # 6. Записываем событие в журнал
    db.execute(text("""
        INSERT INTO event_logs (
            employee_id, action_type, object_type, object_id
        )
        VALUES (NULL, 'Заселение', 'booking', :id)
    """), {"id": booking_id})

    db.commit()


def check_out_booking(db: Session, booking_id: int) -> dict:
    row = db.execute(text("""
        SELECT
            b.status_id,
            bs.title AS status,
            b.check_out AS planned_check_out,
            b.total_cost
        FROM bookings b
        JOIN booking_statuses bs ON bs.id = b.status_id
        WHERE b.id = :id
        FOR UPDATE OF b
    """), {"id": booking_id}).mappings().first()

    if row is None:
        raise BookingNotFoundException()

    if row["status_id"] != references.booking_statuses["in_progress"]:
        raise ConflictException(
            f"Нельзя выселить бронь в статусе «{row['status']}»"
        )

    # Записываем фактическое время выезда
    db.execute(text("""
        UPDATE booking_rooms
        SET actual_out = NOW()
        WHERE booking_id = :id
    """), {"id": booking_id})

    # Завершаем бронирование
    db.execute(text("""
        UPDATE bookings
        SET status_id = :status_id
        WHERE id = :id
    """), {
        "id": booking_id,
        "status_id": references.booking_statuses["completed"],
    })

    # Номера отправляются на уборку
    db.execute(text("""
        UPDATE rooms
        SET status_id = (
            SELECT id FROM room_statuses
            WHERE title = 'Требует уборки'
        )
        WHERE id IN (
            SELECT room_id
            FROM booking_rooms
            WHERE booking_id = :id
        )
    """), {"id": booking_id})

    # Получаем фактические даты и тарифы
    rooms = db.execute(text("""
        SELECT
            br.actual_in,
            br.actual_out,
            rt.base_rate,
            rt.season_coeff
        FROM booking_rooms br
        JOIN rooms r ON r.id = br.room_id
        JOIN room_types rt ON rt.id = r.room_type_id
        WHERE br.booking_id = :id
    """), {"id": booking_id}).mappings().all()

    if not rooms:
        raise ConflictException("У бронирования нет номеров")

    from decimal import Decimal

    proposed_total = Decimal("0.00")

    for room in rooms:
        if room["actual_in"] is None or room["actual_out"] is None:
            raise ConflictException(
                "Не удалось определить фактические даты проживания"
            )

        proposed_total += calc_cost(
            room["base_rate"],
            room["season_coeff"],
            room["actual_in"],
            room["actual_out"],
        )

    actual_out = max(room["actual_out"] for room in rooms)

    recalculation_required = (
        actual_out.date() != row["planned_check_out"].date()
    )

    db.execute(text("""
        INSERT INTO event_logs (
            employee_id, action_type, object_type, object_id,
            old_value, new_value
        )
        VALUES (
            NULL, 'Выселение', 'booking', :id,
            'Исполняется', 'Завершено'
        )
    """), {"id": booking_id})

    db.commit()

    return {
        "booking_id": booking_id,
        "status": "Завершено",
        "recalculation_required": recalculation_required,
        "old_total_cost": row["total_cost"],
        "proposed_total_cost": proposed_total,
        "message": (
            "Фактическая дата выезда отличается от плановой. "
            "Предлагается пересчитать стоимость."
            if recalculation_required
            else "Перерасчёт стоимости не требуется."
        ),
    }


def recalculate_booking_cost(db: Session, booking_id: int) -> dict:
    booking = db.execute(text("""
        SELECT b.status_id, b.total_cost, bs.title AS status
        FROM bookings b
        JOIN booking_statuses bs ON bs.id = b.status_id
        WHERE b.id = :id
        FOR UPDATE OF b
    """), {"id": booking_id}).mappings().first()

    if booking is None:
        raise BookingNotFoundException()

    if booking["status_id"] != references.booking_statuses["completed"]:
        raise ConflictException(
            "Перерасчёт возможен только после выселения"
        )

    rooms = db.execute(text("""
        SELECT
            br.id AS booking_room_id,
            br.actual_in,
            br.actual_out,
            rt.base_rate,
            rt.season_coeff
        FROM booking_rooms br
        JOIN rooms r ON r.id = br.room_id
        JOIN room_types rt ON rt.id = r.room_type_id
        WHERE br.booking_id = :id
    """), {"id": booking_id}).mappings().all()

    from decimal import Decimal

    new_total = Decimal("0.00")

    for room in rooms:
        if room["actual_in"] is None or room["actual_out"] is None:
            raise ConflictException(
                "Не удалось определить фактические даты проживания"
            )

        room_cost = calc_cost(
            room["base_rate"],
            room["season_coeff"],
            room["actual_in"],
            room["actual_out"],
        )

        new_total += room_cost

        db.execute(text("""
            UPDATE booking_rooms
            SET cost = :cost
            WHERE id = :id
        """), {
            "cost": room_cost,
            "id": room["booking_room_id"],
        })

    old_total = booking["total_cost"]

    db.execute(text("""
        UPDATE bookings
        SET total_cost = :total
        WHERE id = :id
    """), {
        "total": new_total,
        "id": booking_id,
    })

    db.execute(text("""
        INSERT INTO event_logs (
            employee_id, action_type, object_type,
            object_id, old_value, new_value
        )
        VALUES (
            NULL, 'Перерасчёт стоимости', 'booking',
            :id, :old_value, :new_value
        )
    """), {
        "id": booking_id,
        "old_value": str(old_total),
        "new_value": str(new_total),
    })

    db.commit()

    return {
        "booking_id": booking_id,
        "old_total_cost": old_total,
        "new_total_cost": new_total,
        "message": "Стоимость бронирования пересчитана",
    }

def _transfer_recipients(db: Session, new_hotel_id: int) -> list[str]:
    """Руководитель (manager) + администраторы принимающего отеля."""
    rows = db.execute(text("""
        SELECT DISTINCT e.email
        FROM employees e
        JOIN roles ro ON ro.id = e.role_id
        WHERE e.email IS NOT NULL AND e.email <> ''
          AND NOT e.is_blocked
          AND (ro.code = 'manager' OR (ro.code = 'admin' AND e.hotel_id = :hotel_id))
    """), {"hotel_id": new_hotel_id}).mappings().all()
    emails = [r["email"] for r in rows]
    if not emails and NOTIFY_EMAIL:
        emails = [x.strip() for x in NOTIFY_EMAIL.split(",") if x.strip()]
    return emails

def update_booking(db: Session, booking_id: int, cmd: "UpdateBooking") -> None:
    booking = db.execute(text("""
        SELECT
            b.status_id,
            b.check_in,
            b.check_out,
            b.guests_count,
            bs.title AS status
        FROM bookings b
        JOIN booking_statuses bs ON bs.id = b.status_id
        WHERE b.id = :id
        FOR UPDATE OF b
    """), {"id": booking_id}).mappings().first()

    if booking is None:
        raise BookingNotFoundException()

    if booking["status_id"] in (
        references.booking_statuses["completed"],
        references.booking_statuses["cancelled"],
    ):
        raise ConflictException(
            f"Нельзя изменить бронь в статусе «{booking['status']}»"
        )

    rooms = db.execute(text("""
        SELECT
            br.id AS booking_room_id,
            br.room_id,
            rt.capacity,
            rt.base_rate,
            rt.season_coeff
        FROM booking_rooms br
        JOIN rooms r ON r.id = br.room_id
        JOIN room_types rt ON rt.id = r.room_type_id
        WHERE br.booking_id = :id
    """), {"id": booking_id}).mappings().all()

    if not rooms:
        raise ConflictException("У бронирования нет номеров")

    new_check_in = cmd.check_in or booking["check_in"]
    new_check_out = cmd.check_out or booking["check_out"]
    new_guests = (
        cmd.guests_count
        if cmd.guests_count is not None
        else booking["guests_count"]
    )

    new_room_id = cmd.room_id

    if new_check_out <= new_check_in:
        raise ConflictException("Дата выезда должна быть позже даты заезда")

    if (
        booking["status_id"] == references.booking_statuses["in_progress"]
        and new_check_out <= datetime.now()
    ):
        raise ConflictException("Нельзя продлить бронь на прошедшие даты")

    if new_room_id is not None:
        if len(rooms) > 1:
            raise ConflictException(
                "Для группового бронирования используйте перенос номера"
            )

        if booking["status_id"] == references.booking_statuses["in_progress"]:
            raise ConflictException(
                "Для смены номера при заселённой брони используйте перенос"
            )

        room = db.execute(text("""
            SELECT rt.capacity, rt.base_rate, rt.season_coeff
            FROM rooms r
            JOIN room_types rt ON rt.id = r.room_type_id
            WHERE r.id = :room_id
        """), {"room_id": new_room_id}).mappings().first()

        if room is None:
            raise RoomNotFoundException()

        target_rooms = [{
            "booking_room_id": rooms[0]["booking_room_id"],
            "room_id": new_room_id,
            "capacity": room["capacity"],
            "base_rate": room["base_rate"],
            "season_coeff": room["season_coeff"],
        }]
    else:
        target_rooms = rooms

    # Проверяем общую вместимость
    if new_guests > sum(room["capacity"] for room in target_rooms):
        raise CapacityExceededException()

    # Блокируем номера на время изменения бронирования
    for room_id in sorted(set(room["room_id"] for room in target_rooms)):
        db.execute(text("""
            SELECT id
            FROM rooms
            WHERE id = :room_id
            FOR UPDATE
        """), {"room_id": room_id})

    # Проверяем доступность номеров
    for room in target_rooms:
        busy = db.execute(text("""
            SELECT 1
            FROM booking_rooms br
            JOIN bookings b ON b.id = br.booking_id
            WHERE br.room_id = :room_id
              AND br.booking_id <> :id
              AND b.status_id NOT IN (:cancelled_id, :completed_id)
              AND b.check_in < :check_out
              AND b.check_out > :check_in
            LIMIT 1
        """), {
            "room_id": room["room_id"],
            "id": booking_id,
            "cancelled_id": references.booking_statuses["cancelled"],
            "completed_id": references.booking_statuses["completed"],
            "check_in": new_check_in,
            "check_out": new_check_out,
        }).first()

        if busy:
            raise RoomNotAvailableException(room["room_id"])

        old_hotels = db.execute(text("""
        SELECT h.id AS hotel_id, h.name AS hotel_name,
               STRING_AGG(r.number, ', ' ORDER BY r.number) AS room_numbers
        FROM booking_rooms br
        JOIN rooms r ON r.id = br.room_id
        JOIN hotels h ON h.id = r.hotel_id
        WHERE br.booking_id = :id
        GROUP BY h.id, h.name
    """), {"id": booking_id}).mappings().all()
    new_hotels = db.execute(text("""
        SELECT h.id AS hotel_id, h.name AS hotel_name,
               STRING_AGG(r.number, ', ' ORDER BY r.number) AS room_numbers
        FROM rooms r
        JOIN hotels h ON h.id = r.hotel_id
        WHERE r.id = ANY(:room_ids)
        GROUP BY h.id, h.name
    """), {"room_ids": [r["room_id"] for r in target_rooms]}).mappings().all()
    hotels_changed = {h["hotel_id"] for h in old_hotels} != {h["hotel_id"] for h in new_hotels}

    # Пересчитываем стоимость каждого номера
    from decimal import Decimal

    total = Decimal("0.00")

    for room in target_rooms:
        cost = calc_cost(
            room["base_rate"],
            room["season_coeff"],
            new_check_in,
            new_check_out,
        )
        total += cost

        db.execute(text("""
            UPDATE booking_rooms
            SET room_id = :room_id, cost = :cost
            WHERE id = :booking_room_id
        """), {
            "room_id": room["room_id"],
            "cost": cost,
            "booking_room_id": room["booking_room_id"],
        })

    db.execute(text("""
        UPDATE bookings
        SET check_in = :ci,
            check_out = :co,
            guests_count = :gc,
            total_cost = :total
        WHERE id = :id
    """), {
        "ci": new_check_in,
        "co": new_check_out,
        "gc": new_guests,
        "total": total,
        "id": booking_id,
    })

    old_value = (
        f"rooms={[r['room_id'] for r in rooms]}, "
        f"in={booking['check_in']}, out={booking['check_out']}, "
        f"guests={booking['guests_count']}"
    )
    new_value = (
        f"rooms={[r['room_id'] for r in target_rooms]}, "
        f"in={new_check_in}, out={new_check_out}, guests={new_guests}"
    )

    action_type = "Перенос" if hotels_changed else "Изменение"
    db.execute(text("""
        INSERT INTO event_logs (
            employee_id, action_type, object_type,
            object_id, old_value, new_value
        )
        VALUES (NULL, :action_type, 'booking', :id, :old_value, :new_value)
    """), {
        "action_type": action_type,
        "id": booking_id,
        "old_value": old_value,
        "new_value": new_value,
    })

    db.commit()

    if hotels_changed:
        try:
            booking = get_booking(db, booking_id)
            new_hotel = new_hotels[0]
            old_hotel = old_hotels[0]
            send_transfer_notification(
                booking,
                old_hotel["hotel_name"], old_hotel["room_numbers"],
                new_hotel["hotel_name"], new_hotel["room_numbers"],
                _transfer_recipients(db, new_hotel["hotel_id"]),
            )
        except Exception as exc:
            print(f"[email] Не удалось отправить уведомление о переносе по брони {booking_id}: {exc}")


def change_dates(
    db: Session,
    booking_id: int,
    check_in: datetime,
    check_out: datetime,
) -> None:
    update_booking(
        db,
        booking_id,
        UpdateBooking(check_in=check_in, check_out=check_out),
    )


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