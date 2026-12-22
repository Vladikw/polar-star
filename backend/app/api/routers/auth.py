from fastapi import APIRouter, Depends, HTTPException, Response, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.auth import get_current_employee
from app.core.config import (
    ACCESS_TOKEN_EXPIRE_MINUTES,
    COOKIE_SECURE,
    JWT_ALGORITHM,
    JWT_SECRET_KEY,
)
from app.core.security import verify_password
from app.db.session import get_db
from app.models.employee import Employee, Role

from datetime import datetime, timedelta, timezone
import jwt


router = APIRouter(prefix="/auth", tags=["Авторизация"])


class LoginRequest(BaseModel):
    login: str = Field(min_length=1, max_length=100)
    password: str = Field(min_length=1, max_length=128)


class EmployeeAuthResponse(BaseModel):
    id: int
    login: str
    first_name: str
    last_name: str
    middle_name: str | None
    hotel_id: int | None
    role_id: int
    role_code: str
    role_title: str
    rights: list[str]


def make_employee_response(employee: Employee, role: Role):
    return EmployeeAuthResponse(
        id=employee.id,
        login=employee.login,
        first_name=employee.first_name,
        last_name=employee.last_name,
        middle_name=employee.middle_name,
        hotel_id=employee.hotel_id,
        role_id=role.id,
        role_title=role.title,
        role_code=role.code,
        rights=role.rights or [],
    )


@router.post("/login", response_model=EmployeeAuthResponse)
def login(
    data: LoginRequest,
    response: Response,
    db: Session = Depends(get_db),
):
    if not JWT_SECRET_KEY:
        raise RuntimeError("JWT_SECRET_KEY не задан в .env")

    employee = (
        db.query(Employee)
        .filter(Employee.login == data.login)
        .first()
    )

    if (
        employee is None
        or employee.is_blocked
        or not verify_password(data.password, employee.password_hash)
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Неверный логин или пароль",
        )

    role = db.get(Role, employee.role_id)

    if role is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Для сотрудника не назначена роль",
        )

    expires_at = datetime.now(timezone.utc) + timedelta(
        minutes=ACCESS_TOKEN_EXPIRE_MINUTES
    )

    token = jwt.encode(
        {
            "sub": str(employee.id),
            "exp": expires_at,
        },
        JWT_SECRET_KEY,
        algorithm=JWT_ALGORITHM,
    )

    response.set_cookie(
        key="access_token",
        value=token,
        httponly=True,
        secure=COOKIE_SECURE,
        samesite="lax",
        max_age=ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        path="/",
    )

    return make_employee_response(employee, role)


@router.post("/logout")
def logout(response: Response):
    response.delete_cookie(
        key="access_token",
        httponly=True,
        secure=COOKIE_SECURE,
        samesite="lax",
        path="/",
    )
    return {"message": "Выход выполнен"}


@router.get("/me", response_model=EmployeeAuthResponse)
def get_me(
    employee: Employee = Depends(get_current_employee),
    db: Session = Depends(get_db),
):
    role = db.get(Role, employee.role_id)

    if role is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Для сотрудника не назначена роль",
        )

    return make_employee_response(employee, role)
