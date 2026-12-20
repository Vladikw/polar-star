from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.schemas.user import RoleCreate, RoleResponse, RoleUpdate
from app.commands.roles import create_role, update_role
from app.db.session import get_db
from app.queries.roles import get_role, list_roles

router = APIRouter(prefix="/roles", tags=["Роли"])

@router.get("", response_model=list[RoleResponse])
def index(db: Session = Depends(get_db)):
    return list_roles(db)

@router.get("/{role_id}", response_model=RoleResponse)
def show(role_id: int, db: Session = Depends(get_db)):
    return get_role(db, role_id)

@router.post("", response_model=RoleResponse, status_code=status.HTTP_201_CREATED)
def create(payload: RoleCreate, db: Session = Depends(get_db)):
    return create_role(db, payload)

@router.put("/{role_id}", response_model=RoleResponse)
def update(role_id: int, payload: RoleUpdate, db: Session = Depends(get_db)):
    return update_role(db, role_id, payload)