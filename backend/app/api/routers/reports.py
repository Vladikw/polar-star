from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.schemas.report import LoadPlanItem, ReportResponse
from app.db.session import get_db
from app.queries.reports import generate_report, get_load_plan

from app.core.permissions import require_permission

router = APIRouter(prefix="/reports", tags=["Отчёты"])

def _check_dates(date_from: date, date_to: date) -> None:
    if date_to < date_from:
        raise HTTPException(status_code=422, detail="Дата окончания периода раньше даты начала")

@router.get("/load-plan", response_model=list[LoadPlanItem])
def load_plan(
    date_from: date = Query(...),
    date_to: date = Query(...),
    hotel_id: int | None = None,
    db: Session = Depends(get_db),
    current_employee=Depends(require_permission("reports.read")),
):
    _check_dates(date_from, date_to)
    return get_load_plan(db, date_from, date_to, hotel_id)

@router.get("", response_model=ReportResponse)
def summary(
    date_from: date = Query(...),
    date_to: date = Query(...),
    hotel_id: int | None = None,
    db: Session = Depends(get_db),
    current_employee=Depends(require_permission("reports.read")),
):
    _check_dates(date_from, date_to)
    return generate_report(db, date_from, date_to, hotel_id)