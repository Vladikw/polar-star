
from fastapi import HTTPException, status

from app.models.employee import Employee


def check_hotel_access(
    employee: Employee,
    hotel_id: int,
) -> None:
    if employee.hotel_id is None or employee.hotel_id != hotel_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Нет доступа к данным этого отеля",
        )
