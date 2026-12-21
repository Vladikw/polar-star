import jwt
from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.core.config import JWT_SECRET_KEY, JWT_ALGORITHM
from app.db.session import get_db
from app.models.employee import Employee


def get_current_employee(
    request: Request,
    db: Session = Depends(get_db),
) -> Employee:
    token = request.cookies.get("access_token")

    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Необходима авторизация",
        )

    if not JWT_SECRET_KEY:
        raise RuntimeError("JWT_SECRET_KEY не задан в .env")

    try:
        payload = jwt.decode(
            token,
            JWT_SECRET_KEY,
            algorithms=[JWT_ALGORITHM],
        )
        employee_id = int(payload.get("sub"))
    except (jwt.InvalidTokenError, TypeError, ValueError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Недействительный или просроченный токен",
        )

    employee = db.get(Employee, employee_id)

    if employee is None or employee.is_blocked:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Учётная запись недоступна",
        )

    return employee


def get_optional_current_employee(
    request: Request,
    db: Session = Depends(get_db),
) -> Employee | None:
    token = request.cookies.get("access_token")

    if not token:
        return None

    if not JWT_SECRET_KEY:
        raise RuntimeError("JWT_SECRET_KEY не задан в .env")

    try:
        payload = jwt.decode(
            token,
            JWT_SECRET_KEY,
            algorithms=[JWT_ALGORITHM],
        )
        employee_id = int(payload.get("sub"))
    except (jwt.InvalidTokenError, TypeError, ValueError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Недействительный или просроченный токен",
        )

    employee = db.get(Employee, employee_id)

    if employee is None or employee.is_blocked:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Учётная запись недоступна",
        )

    return employee