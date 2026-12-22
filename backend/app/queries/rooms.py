from datetime import datetime

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.exceptions import RoomNotFoundException
from app.domain.pricing import calc_cost

def _busy(room_expr: str) -> str:
    """Проверка занятости номера на период :check_in..:check_out."""
    return f"""
        EXISTS (
            SELECT 1
            FROM booking_rooms br
            JOIN bookings b ON b.id = br.booking_id
            JOIN booking_statuses bs ON bs.id = b.status_id
            WHERE br.room_id = {room_expr}
                            AND bs.title NOT IN ('Отменено', 'Завершено')
              AND NOT (
                  bs.title = 'Создано'
                  AND b.created_at <= NOW() - INTERVAL '15 minutes'
              )
              AND b.check_in < :check_out
              AND b.check_out > :check_in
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
                   rt.season_coeff,
                   rt.image_urls
            FROM rooms r
            JOIN hotels h ON h.id = r.hotel_id
            JOIN room_types rt ON rt.id = r.room_type_id
            WHERE rt.capacity >= :guests
              AND (
                  CAST(:hotel_id AS INTEGER) IS NULL
                  OR r.hotel_id = CAST(:hotel_id AS INTEGER)
              )
              AND (
                  CAST(:pattern AS TEXT) IS NULL
                  OR r.equipment ILIKE CAST(:pattern AS TEXT)
              )
              AND NOT {_busy("r.id")}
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
            room.pop("base_rate"),
            room.pop("season_coeff"),
            check_in,
            check_out,
        )
        rooms.append(room)

    return rooms

def is_room_free(
    db: Session,
    room_id: int,
    check_in: datetime,
    check_out: datetime,
) -> bool:
    busy = db.execute(
        text(f"""
            SELECT 1
            WHERE {_busy(":room_id")}
        """),
        {
            "room_id": room_id,
            "check_in": check_in,
            "check_out": check_out,
        },
    ).first()

    return busy is None


def get_floor_plan(
    db: Session,
    hotel_id: int,
    floor: int,
    check_in: datetime,
    check_out: datetime,
) -> list[dict]:
    rows = db.execute(
        text(f"""
            SELECT r.id AS room_id,
                   r.number,
                   r.floor,
                   r.plan_position,
                   rt.title AS room_type,
                   rt.capacity,
                   NOT {_busy("r.id")} AS is_free
            FROM rooms r
            JOIN room_types rt ON rt.id = r.room_type_id
            WHERE r.hotel_id = :hotel_id
              AND r.floor = :floor
            ORDER BY r.number
        """),
        {
            "hotel_id": hotel_id,
            "floor": floor,
            "check_in": check_in,
            "check_out": check_out
        },
    ).mappings().all()

    return [dict(row) for row in rows]


def list_room_statuses(db: Session) -> list[dict]:
    rows = db.execute(
        text("""
            SELECT id, title
            FROM room_statuses
            ORDER BY id
        """)
    ).mappings().all()

    return [dict(row) for row in rows]


def list_rooms(
    db: Session,
    hotel_id: int | None = None,
    status: str | None = None,
    floor: int | None = None,
) -> list[dict]:
    conditions = []
    params: dict = {}

    if hotel_id is not None:
        conditions.append("r.hotel_id = :hotel_id")
        params["hotel_id"] = hotel_id

    if status:
        conditions.append("rs.title = :status")
        params["status"] = status

    if floor is not None:
        conditions.append("r.floor = :floor")
        params["floor"] = floor

    where = " WHERE " + " AND ".join(conditions) if conditions else ""

    rows = db.execute(
        text(f"""
            SELECT r.id,
                   r.hotel_id,
                   h.name AS hotel_name,
                   r.room_type_id,
                   rt.title AS room_type,
                   r.status_id,
                   rs.title AS status,
                   r.number,
                   r.floor,
                   r.equipment,
                   r.plan_position
            FROM rooms r
            JOIN hotels h ON h.id = r.hotel_id
            JOIN room_types rt ON rt.id = r.room_type_id
            JOIN room_statuses rs ON rs.id = r.status_id
            {where}
            ORDER BY r.hotel_id, r.floor, r.number
        """),
        params,
    ).mappings().all()

    return [dict(row) for row in rows]


def get_room(db: Session, room_id: int) -> dict:
    row = db.execute(
        text("""
            SELECT r.id,
                   r.hotel_id,
                   h.name AS hotel_name,
                   r.room_type_id,
                   rt.title AS room_type,
                   r.status_id,
                   rs.title AS status,
                   r.number,
                   r.floor,
                   r.equipment,
                   r.plan_position
            FROM rooms r
            JOIN hotels h ON h.id = r.hotel_id
            JOIN room_types rt ON rt.id = r.room_type_id
            JOIN room_statuses rs ON rs.id = r.status_id
            WHERE r.id = :room_id
        """),
        {"room_id": room_id},
    ).mappings().first()

    if row is None:
        raise RoomNotFoundException()

    return dict(row)


def find_available_rooms_for_group(
    db: Session,
    check_in: datetime,
    check_out: datetime,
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
            WHERE (
                  CAST(:hotel_id AS INTEGER) IS NULL
                  OR r.hotel_id = CAST(:hotel_id AS INTEGER)
              )
              AND (
                  CAST(:pattern AS TEXT) IS NULL
                  OR r.equipment ILIKE CAST(:pattern AS TEXT)
              )
              AND NOT {_busy("r.id")}
            ORDER BY h.id, r.number
        """),
        {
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
            room.pop("base_rate"),
            room.pop("season_coeff"),
            check_in,
            check_out,
        )
        rooms.append(room)

    return rooms