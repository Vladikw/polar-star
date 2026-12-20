from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routers import (
    audit,
    bookings,
    guests,
    hotels,
    reports,
    roles,
    room_types,
    rooms,
    users,
)
from app.core.errors import register_error_handlers


app = FastAPI(
    title="Полярная звезда",
    description="Система управления сетью мини-отелей",
    version="0.1.0",
)

register_error_handlers(app)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def home():
    return {"message": "Добро пожаловать в систему Полярная звезда!"}


@app.get("/health")
def health_check():
    return {"status": "ok"}


app.include_router(bookings.router)
app.include_router(guests.router)
app.include_router(rooms.router)
app.include_router(hotels.router)
app.include_router(audit.router)
app.include_router(room_types.router)
app.include_router(reports.router)
app.include_router(roles.router)
app.include_router(users.router)