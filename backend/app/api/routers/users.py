from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.schemas.user import EmployeeCreate, EmployeeResponse, EmployeeUpdate
from app.commands.users import create_employee, set_blocked, update_employee
from app.db.session import get_db
from app.queries.users import get_employee, list_employees

router = APIRouter(prefix="/users", tags=["Сотрудники"])

@router.get("", response_model=list[EmployeeResponse])
def index(
    role_id: int | None = None,
    is_blocked: bool | None = None,
    db: Session = Depends(get_db),
):
    return list_employees(db, role_id=role_id, is_blocked=is_blocked)

@router.get("/{employee_id}", response_model=EmployeeResponse)
def show(employee_id: int, db: Session = Depends(get_db)):
    return get_employee(db, employee_id)

@router.post("", response_model=EmployeeResponse, status_code=status.HTTP_201_CREATED)
def create(payload: EmployeeCreate, db: Session = Depends(get_db)):
    return create_employee(db, payload)

@router.put("/{employee_id}", response_model=EmployeeResponse)
def update(employee_id: int, payload: EmployeeUpdate, db: Session = Depends(get_db)):
    return update_employee(db, employee_id, payload)

@router.post("/{employee_id}/block", response_model=EmployeeResponse)
def block(employee_id: int, db: Session = Depends(get_db)):
    return set_blocked(db, employee_id, True)

@router.post("/{employee_id}/unblock", response_model=EmployeeResponse)
def unblock(employee_id: int, db: Session = Depends(get_db)):
    return set_blocked(db, employee_id, False)