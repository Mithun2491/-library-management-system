from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.core.scheduler import create_scheduler
from app.routers.auth import router as auth_router
from app.routers.books import admin_router as admin_books_router
from app.routers.books import router as books_router
from app.routers.borrow import router as borrow_router
from app.routers.notifications import router as notifications_router
from app.routers.recommendations import router as recommendations_router
from app.routers.reservations import admin_router as admin_reservations_router
from app.routers.reservations import router as reservations_router
from app.routers.users import router as users_router


@asynccontextmanager
async def lifespan(_: FastAPI):
    scheduler = create_scheduler()
    scheduler.start()
    try:
        yield
    finally:
        scheduler.shutdown(wait=False)


app = FastAPI(title="Library Management System", lifespan=lifespan)
app.include_router(auth_router)
app.include_router(users_router)
app.include_router(admin_books_router)
app.include_router(admin_reservations_router)
app.include_router(books_router)
app.include_router(borrow_router)
app.include_router(reservations_router)
app.include_router(recommendations_router)
app.include_router(notifications_router)
