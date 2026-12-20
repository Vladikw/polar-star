from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api.schemas.user import EmployeeCreate, EmployeeUpdate
from app.core.exceptions import ConflictException, NotFoundException
from app.core.security import hash_password
from app.queries.users import get_employee
from app.services.audit_service import write_log

def _check_role(db: Session, role_id: int) -> None:
    if db.execute(text("SELECT 1 FROM roles WHERE id = :id"), {"id": role_id}).first() is None:
        raise NotFoundException("Роль не найдена")

def create_employee(db: Session, cmd: EmployeeCreate, employee_id: int | None = None) -> dict:
    if db.execute(
        text("SELECT 1 FROM employees WHERE login = :login"), {"login": cmd.login}
    ).first():
        raise ConflictException(f"Логин «{cmd.login}» уже занят")
    _check_role(db, cmd.role_id)

    row = db.execute(
        text("""
            INSERT INTO employees
                (hotel_id, role_id, login, password_hash,
                 last_name, first_name, middle_name)
            VALUES
                (:hotel_id, :role_id, :login, :password_hash,
                 :last_name, :first_name, :middle_name)
            RETURNING id
        """),
        {
            "hotel_id": cmd.hotel_id,
            "role_id": cmd.role_id,
            "login": cmd.login,
            "password_hash": hash_password(cmd.password),
            "last_name": cmd.last_name,
            "first_name": cmd.first_name,
            "middle_name": cmd.middle_name,
        },
    ).scalar_one()

    write_log(
        db, employee_id=employee_id, action_type="Создание",
        object_type="employee", object_id=row, new_value=cmd.login,
    )
    db.commit()
    return get_employee(db, row)

def update_employee(db: Session, target_id: int, cmd: EmployeeUpdate,
                    employee_id: int | None = None) -> dict:
    current = get_employee(db, target_id)
    data = cmd.model_dump(exclude_none=True)

    if "role_id" in data:
        _check_role(db, data["role_id"])

    password = data.pop("password", None)
    new = {**current, **data}
    params = {
        "id": target_id,
        "hotel_id": new["hotel_id"],
        "role_id": new["role_id"],
        "last_name": new["last_name"],
        "first_name": new["first_name"],
        "middle_name": new["middle_name"],
    }
    set_password = ""
    if password:
        set_password = ", password_hash = :password_hash"
        params["password_hash"] = hash_password(password)

    db.execute(
        text(f"""
            UPDATE employees
            SET hotel_id = :hotel_id, role_id = :role_id,
                last_name = :last_name, first_name = :first_name,
                middle_name = :middle_name{set_password}
            WHERE id = :id
        """),
        params,
    )
    write_log(
        db, employee_id=employee_id, action_type="Изменение",
        object_type="employee", object_id=target_id,
        old_value=f"role_id={current['role_id']}, hotel_id={current['hotel_id']}",
        new_value=f"role_id={new['role_id']}, hotel_id={new['hotel_id']}",
    )
    db.commit()
    return get_employee(db, target_id)

def set_blocked(db: Session, target_id: int, blocked: bool,
                employee_id: int | None = None) -> dict:
    get_employee(db, target_id)
    db.execute(
        text("UPDATE employees SET is_blocked = :blocked WHERE id = :id"),
        {"blocked": blocked, "id": target_id},
    )
    write_log(
        db, employee_id=employee_id,
        action_type="Блокировка" if blocked else "Разблокировка",
        object_type="employee", object_id=target_id,
        old_value=str(not blocked), new_value=str(blocked),
    )
    db.commit()
    return get_employee(db, target_id)