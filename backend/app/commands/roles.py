from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api.schemas.user import RoleCreate, RoleUpdate
from app.core.exceptions import ConflictException
from app.queries.roles import get_role
from app.services.audit_service import write_log

def create_role(db: Session, cmd: RoleCreate, employee_id: int | None = None) -> dict:
    exists = db.execute(
        text("SELECT 1 FROM roles WHERE title = :title"), {"title": cmd.title}
    ).first()
    if exists:
        raise ConflictException(f"Роль «{cmd.title}» уже существует")

    row = db.execute(
        text("""
            INSERT INTO roles (title, rights)
            VALUES (:title, CAST(:rights AS TEXT[]))
            RETURNING id, title, rights
        """),
        {"title": cmd.title, "rights": cmd.rights},
    ).mappings().one()

    write_log(
        db, employee_id=employee_id, action_type="Создание",
        object_type="role", object_id=row["id"], new_value=row["title"],
    )
    db.commit()
    return dict(row)

def update_role(db: Session, role_id: int, cmd: RoleUpdate, employee_id: int | None = None) -> dict:
    current = get_role(db, role_id)
    data = cmd.model_dump(exclude_none=True)

    if "title" in data and data["title"] != current["title"]:
        dup = db.execute(
            text("SELECT 1 FROM roles WHERE title = :title AND id <> :id"),
            {"title": data["title"], "id": role_id},
        ).first()
        if dup:
            raise ConflictException(f"Роль «{data['title']}» уже существует")

    new = {**current, **data}
    row = db.execute(
        text("""
            UPDATE roles
            SET title = :title, rights = CAST(:rights AS TEXT[])
            WHERE id = :id
            RETURNING id, title, rights
        """),
        {"id": role_id, "title": new["title"], "rights": new["rights"]},
    ).mappings().one()

    write_log(
        db, employee_id=employee_id, action_type="Изменение",
        object_type="role", object_id=role_id,
        old_value=f"title={current['title']}, rights={current['rights']}",
        new_value=f"title={row['title']}, rights={row['rights']}",
    )
    db.commit()
    return dict(row)