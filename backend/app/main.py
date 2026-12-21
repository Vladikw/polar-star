from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routers import (
    audit,
    auth,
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
from app.core.reference_data import references
from app.db.session import SessionLocal


@asynccontextmanager
async def lifespan(app: FastAPI):
    db = SessionLocal()

    try:
        references.load(db)
        print("Справочники успешно загружены")
    except Exception as exc:
        raise RuntimeError(
            f"Ошибка загрузки справочников: {exc}"
        ) from exc
    finally:
        db.close()

    yield


app = FastAPI(
    title="Полярная звезда",
    description="Система управления сетью мини-отелей",
    version="0.1.0",
    lifespan=lifespan,
)

register_error_handlers(app)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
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
app.include_router(auth.router)
