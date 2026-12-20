from datetime import datetime

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.domain.pricing import calc_cost


def find_available_rooms(
    db: Session,
    check_in: datetime,
    check_out: datetime,
    guests: int,
    hotel_id: int | None,
    wishes: str | None,
) -> list[dict]:
    pattern = f"%{wishes.strip()}%" if wishes and wishes.strip() else None

    rows = db.execute(
        text("""
            SELECT r.id AS room_id,
                   h.id AS hotel_id,
                   h.name AS hotel_name,
                   r.number,
                   r.floor,
                   r.equipment,
                   rt.title AS room_type,
                   rt.capacity,
                   rt.base_rate,
                   rt.season_coeff
            FROM rooms r
            JOIN hotels h ON h.id = r.hotel_id
            JOIN room_types rt ON rt.id = r.room_type_id
            WHERE rt.capacity >= :guests
              AND (CAST(:hotel_id AS INTEGER) IS NULL OR r.hotel_id = CAST(:hotel_id AS INTEGER))
              AND (CAST(:pattern AS TEXT) IS NULL OR r.equipment ILIKE CAST(:pattern AS TEXT))
              AND NOT EXISTS (
                  SELECT 1
                  FROM booking_rooms br
                  JOIN bookings b ON b.id = br.booking_id
                  JOIN booking_statuses bs ON bs.id = b.status_id
                  WHERE br.room_id = r.id
                    AND bs.title NOT IN ('Отменено', 'Завершено')
                    -- неоплаченная бронь с истёкшим сроком номер не держит
                    AND NOT (
                        bs.title = 'Создано'
                        AND b.created_at <= NOW() - INTERVAL '15 minutes'
                    )
                    AND b.check_in < :check_out
                    AND b.check_out > :check_in
              )
            ORDER BY h.id, r.number
        """),
        {
            "guests": guests,
            "hotel_id": hotel_id,
            "pattern": pattern,
            "check_in": check_in,
            "check_out": check_out,
        },
    ).mappings().all()

    rooms = []
    for row in rows:
        room = dict(row)
        room["total_cost"] = calc_cost(
            room.pop("base_rate"), room.pop("season_coeff"), check_in, check_out
        )
        rooms.append(room)
    return rooms


def is_room_free(
    db: Session, room_id: int, check_in: datetime, check_out: datetime
) -> bool:
    busy = db.execute(
        text("""
            SELECT 1
            FROM booking_rooms br
            JOIN bookings b ON b.id = br.booking_id
            JOIN booking_statuses bs ON bs.id = b.status_id
            WHERE br.room_id = :room_id
              AND bs.title NOT IN ('Отменено', 'Завершено')
              AND NOT (
                        bs.title = 'Создано'
                        AND b.created_at <= NOW() - INTERVAL '15 minutes'
                    )
              AND b.check_in < :check_out
              AND b.check_out > :check_in
            LIMIT 1
        """),
        {"room_id": room_id, "check_in": check_in, "check_out": check_out},
    ).first()
    return busy is None