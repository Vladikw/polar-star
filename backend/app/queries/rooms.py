from datetime import datetime

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.domain.pricing import calc_cost

BOOKING_STATUS_CANCELLED = 5

def _busy(room_expr: str) -> str:
    """SQL-условие: номер занят на период :check_in..:check_out.

    room_expr: выражение с id номера, например "r.id" или ":room_id".
    Единственное место, где описано правило пересечения периодов.
    """
    return f"""
        EXISTS (
            SELECT 1
            FROM booking_rooms br
            JOIN bookings b ON b.id = br.booking_id
            WHERE br.room_id = {room_expr}
              AND br.is_active = TRUE
              AND b.status_id <> :cancelled_status_id
              AND br.check_in < :check_out
              AND br.check_out > :check_in
        )
    """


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
        text(f"""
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
              AND NOT {_busy("r.id")}
            ORDER BY h.id, r.number
        """),
        {
            "guests": guests,
            "hotel_id": hotel_id,
            "pattern": pattern,
            "check_in": check_in,
            "check_out": check_out,
            "cancelled_status_id": BOOKING_STATUS_CANCELLED,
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
        text(f"SELECT 1 WHERE {_busy(':room_id')}"),
        {
            "room_id": room_id,
            "check_in": check_in,
            "check_out": check_out,
            "cancelled_status_id": BOOKING_STATUS_CANCELLED,
        },
    ).first()
    return busy is None


def get_floor_plan(db: Session, hotel_id: int, floor: int,
                   check_in: datetime, check_out: datetime) -> list[dict]:
    rows = db.execute(
        text(f"""
            SELECT r.id AS room_id, r.number, r.floor, r.plan_position,
                   rt.title AS room_type, rt.capacity,
                   NOT {_busy("r.id")} AS is_free
            FROM rooms r
            JOIN room_types rt ON rt.id = r.room_type_id
            WHERE r.hotel_id = :hotel_id AND r.floor = :floor
            ORDER BY r.number
        """),
        {
            "hotel_id": hotel_id,
            "floor": floor,
            "check_in": check_in,
            "check_out": check_out,
            "cancelled_status_id": BOOKING_STATUS_CANCELLED,
        },
    ).mappings().all()
    return [dict(r) for r in rows]