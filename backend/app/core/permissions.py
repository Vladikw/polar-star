
from fastapi import Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.auth import get_current_employee, get_optional_current_employee
from app.db.session import get_db
from app.models.employee import Employee, Role



def require_permission(permission: str):
    def permission_checker(
        employee: Employee = Depends(get_current_employee),
        db: Session = Depends(get_db),
    ) -> Employee:
        role = db.get(Role, employee.role_id)

        if role is None or permission not in (role.rights or []):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Недостаточно прав для выполнения операции",
            )

        return employee

    return permission_checker


def require_optional_permission(permission: str):
    def permission_checker(
        employee: Employee | None = Depends(get_optional_current_employee),
        db: Session = Depends(get_db),
    ) -> Employee | None:
        # Публичное бронирование без авторизации разрешено
        if employee is None:
            return None

        role = db.get(Role, employee.role_id)

        if role is None or permission not in (role.rights or []):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Недостаточно прав для выполнения операции",
            )

        return employee

    return permission_checker
