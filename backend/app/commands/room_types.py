from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api.schemas.room_type import RoomTypeCreate, RoomTypeUpdate
from app.core.exceptions import ConflictException, NotFoundException
from app.services.audit_service import write_log

def create_room_type(db: Session, cmd: RoomTypeCreate, employee_id: int | None = None) -> dict:
    exists = db.execute(
        text("SELECT 1 FROM room_types WHERE title = :title"), {"title": cmd.title}
    ).first()
    if exists:
        raise ConflictException(f"Тип номера «{cmd.title}» уже существует")

    row = db.execute(
        text("""
            INSERT INTO room_types (title, capacity, base_rate, season_coeff)
            VALUES (:title, :capacity, :base_rate, :season_coeff)
            RETURNING id, title, capacity, base_rate, season_coeff
        """),
        cmd.model_dump(),
    ).mappings().one()

    write_log(
        db, employee_id=employee_id, action_type="Создание",
        object_type="room_type", object_id=row["id"], new_value=row["title"],
    )
    db.commit()
    return dict(row)

def update_room_type(db: Session, room_type_id: int, cmd: RoomTypeUpdate,
                     employee_id: int | None = None) -> dict:
    current = db.execute(
        text("SELECT id, title, capacity, base_rate, season_coeff FROM room_types WHERE id = :id"),
        {"id": room_type_id},
    ).mappings().first()
    if current is None:
        raise NotFoundException("Тип номера не найден")

    data = cmd.model_dump(exclude_none=True)
    if "title" in data and data["title"] != current["title"]:
        dup = db.execute(
            text("SELECT 1 FROM room_types WHERE title = :title AND id <> :id"),
            {"title": data["title"], "id": room_type_id},
        ).first()
        if dup:
            raise ConflictException(f"Тип номера «{data['title']}» уже существует")

    new = {**dict(current), **data}
    row = db.execute(
        text("""
            UPDATE room_types
            SET title = :title, capacity = :capacity,
                base_rate = :base_rate, season_coeff = :season_coeff
            WHERE id = :id
            RETURNING id, title, capacity, base_rate, season_coeff
        """),
        {**new, "id": room_type_id},
    ).mappings().one()

    write_log(
        db, employee_id=employee_id, action_type="Изменение",
        object_type="room_type", object_id=room_type_id,
        old_value=f"title={current['title']}, capacity={current['capacity']}, "
                  f"base_rate={current['base_rate']}, season_coeff={current['season_coeff']}",
        new_value=f"title={row['title']}, capacity={row['capacity']}, "
                  f"base_rate={row['base_rate']}, season_coeff={row['season_coeff']}",
    )
    db.commit()
    return dict(row)