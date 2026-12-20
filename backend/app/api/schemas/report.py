from decimal import Decimal

from pydantic import BaseModel

class LoadPlanItem(BaseModel):
    hotel_name: str
    room_number: str
    floor: int
    date: str
    status: str

class HotelSummary(BaseModel):
    hotel_id: int
    hotel_name: str
    rooms_count: int
    nights_total: int
    nights_occupied: int
    occupancy_percent: float
    revenue: Decimal

class ReportResponse(BaseModel):
    date_from: str
    date_to: str
    rooms_count: int
    nights_total: int
    nights_occupied: int
    occupancy_percent: float
    revenue: Decimal
    hotels: list[HotelSummary]