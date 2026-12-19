from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.api.schemas.hotel import HotelResponse
from app.queries.hotels import list_hotels

router = APIRouter(prefix="/hotels", tags=["Отели"])


@router.get("", response_model=list[HotelResponse])
def index(db: Session = Depends(get_db)):
    return list_hotels(db)