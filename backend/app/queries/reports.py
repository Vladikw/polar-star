
from datetime import date, datetime, time

from sqlalchemy import text
from sqlalchemy.orm import Session


def _period_bounds(date_from: date, date_to: date) -> tuple[datetime, datetime]:
    return (
        datetime.combine(date_from, time.min),
        datetime.combine(date_to, time.max),
    )


def get_load_plan(
    db: Session,
    date_from: date,
    date_to: date,
    hotel_id: int | None = None,
) -> list[dict]:
    """M2: план загрузки номерного фонда по отелям, номерам и датам."""
    rows = db.execute(
        text("""
            WITH days AS (
                SELECT generate_series(
                    CAST(:date_from AS DATE),
                    CAST(:date_to AS DATE),
                    INTERVAL '1 day'
                )::date AS day
            ),
            room_list AS (
                SELECT
                    r.id AS room_id,
                    r.hotel_id,
                    h.name AS hotel_name,
                    r.number AS room_number,
                    r.floor
                FROM rooms r
                JOIN hotels h ON h.id = r.hotel_id
                WHERE CAST(:hotel_id AS INTEGER) IS NULL
                   OR r.hotel_id = CAST(:hotel_id AS INTEGER)
            )
            SELECT
                rl.hotel_name,
                rl.room_number,
                rl.floor,
                d.day::text AS date,
                CASE
                    WHEN EXISTS (
                        SELECT 1
                        FROM booking_rooms br
                        JOIN bookings b ON b.id = br.booking_id
                        JOIN booking_statuses bs ON bs.id = b.status_id
                        WHERE br.room_id = rl.room_id
                          AND bs.title <> 'Отменено'
                          AND b.check_in::date <= d.day
                          AND b.check_out::date > d.day
                    ) THEN 'Занят'
                    ELSE 'Свободен'
                END AS status
            FROM room_list rl
            CROSS JOIN days d
            ORDER BY
                rl.hotel_name,
                rl.floor,
                rl.room_number,
                d.day
        """),
        {
            "date_from": date_from,
            "date_to": date_to,
            "hotel_id": hotel_id,
        },
    ).mappings().all()

    return [dict(row) for row in rows]


def generate_report(
    db: Session,
    date_from: date,
    date_to: date,
    hotel_id: int | None = None,
) -> dict:
    """M3: сводный отчёт по загрузке и выручке за период."""
    rows = db.execute(
        text("""
            WITH days AS (
                SELECT COUNT(*)::int AS nights
                FROM generate_series(
                    CAST(:date_from AS DATE),
                    CAST(:date_to AS DATE),
                    INTERVAL '1 day'
                ) AS d
            ),
            hotels AS (
                SELECT
                    h.id AS hotel_id,
                    h.name AS hotel_name,
                    COUNT(r.id)::int AS rooms_count
                FROM hotels h
                LEFT JOIN rooms r ON r.hotel_id = h.id
                WHERE CAST(:hotel_id AS INTEGER) IS NULL
                   OR h.id = CAST(:hotel_id AS INTEGER)
                GROUP BY h.id, h.name
            ),
            occupied AS (
                SELECT
                    r.hotel_id,
                    COUNT(DISTINCT (br.room_id, d.day))::int AS nights_occupied
                FROM booking_rooms br
                JOIN bookings b ON b.id = br.booking_id
                JOIN booking_statuses bs ON bs.id = b.status_id
                JOIN rooms r ON r.id = br.room_id
                CROSS JOIN LATERAL generate_series(
                    GREATEST(
                        b.check_in::date,
                        CAST(:date_from AS DATE)
                    ),
                    LEAST(
                        b.check_out::date - 1,
                        CAST(:date_to AS DATE)
                    ),
                    INTERVAL '1 day'
                ) AS d(day)
                WHERE bs.title <> 'Отменено'
                  AND b.check_in < CAST(:date_to AS TIMESTAMP) + INTERVAL '1 day'
                  AND b.check_out > CAST(:date_from AS TIMESTAMP)
                GROUP BY r.hotel_id
            ),
            revenue AS (
                SELECT
                    r.hotel_id,
                    COALESCE(SUM(br.cost), 0) AS revenue
                FROM booking_rooms br
                JOIN bookings b ON b.id = br.booking_id
                JOIN booking_statuses bs ON bs.id = b.status_id
                JOIN rooms r ON r.id = br.room_id
                WHERE bs.title <> 'Отменено'
                  AND b.check_in >= CAST(:date_from AS TIMESTAMP)
                  AND b.check_in < CAST(:date_to AS TIMESTAMP) + INTERVAL '1 day'
                GROUP BY r.hotel_id
            )
            SELECT
                h.hotel_id,
                h.hotel_name,
                h.rooms_count,
                (h.rooms_count * (SELECT nights FROM days))::int AS nights_total,
                COALESCE(o.nights_occupied, 0) AS nights_occupied,
                CASE
                    WHEN h.rooms_count * (SELECT nights FROM days) > 0
                    THEN ROUND(
                        COALESCE(o.nights_occupied, 0)::numeric * 100.0
                        / (h.rooms_count * (SELECT nights FROM days)),
                        2
                    )
                    ELSE 0
                END AS occupancy_percent,
                COALESCE(rv.revenue, 0) AS revenue
            FROM hotels h
            LEFT JOIN occupied o ON o.hotel_id = h.hotel_id
            LEFT JOIN revenue rv ON rv.hotel_id = h.hotel_id
            ORDER BY h.hotel_id
        """),
        {
            "date_from": date_from,
            "date_to": date_to,
            "hotel_id": hotel_id,
        },
    ).mappings().all()

    hotels = [dict(row) for row in rows]

    rooms_count = sum(h["rooms_count"] for h in hotels)
    nights_total = sum(h["nights_total"] for h in hotels)
    nights_occupied = sum(h["nights_occupied"] for h in hotels)
    revenue = sum(h["revenue"] for h in hotels)

    occupancy = (
        round(nights_occupied * 100.0 / nights_total, 2)
        if nights_total
        else 0
    )

    return {
        "date_from": date_from.isoformat(),
        "date_to": date_to.isoformat(),
        "rooms_count": rooms_count,
        "nights_total": nights_total,
        "nights_occupied": nights_occupied,
        "occupancy_percent": occupancy,
        "revenue": revenue,
        "hotels": hotels,
    }
