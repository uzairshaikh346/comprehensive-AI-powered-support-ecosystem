"""Health check router."""

from fastapi import APIRouter

from db.connection import check_db_connection

router = APIRouter()


@router.get("/")
async def health_check():
    db_connected = await check_db_connection()
    return {
        "status": "ok",
        "database": "connected" if db_connected else "disconnected",
    }
