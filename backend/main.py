"""FastAPI application entry point."""

import logging

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from db.connection import check_db_connection, init_db
from routers.health import router as health_router
from routers.web_channel import router as web_channel_router
from routers.gmail_channel import router as gmail_channel_router
from routers.whatsapp_channel import router as whatsapp_channel_router
from routers.conversation import router as conversation_router
from routers.tickets import router as tickets_router
from routers.metrics import router as metrics_router

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    logger.info("Initializing database...")
    await init_db()
    db_connected = await check_db_connection()
    status = "connected" if db_connected else "DISCONNECTED"
    logger.info(f"Database status: {status}")
    yield
    # Shutdown (if needed)
    logger.info("Shutting down application...")


app = FastAPI(
    title="Customer Success Digital FTE",
    description="AI Employee for Customer Support",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health_router, prefix="/health", tags=["Health"])
app.include_router(web_channel_router, prefix="/channel/web", tags=["Web Channel"])
app.include_router(gmail_channel_router, prefix="/channel/gmail", tags=["Gmail Channel"])
app.include_router(whatsapp_channel_router, prefix="/channel/whatsapp", tags=["WhatsApp Channel"])
app.include_router(conversation_router, prefix="/conversation", tags=["Conversation"])
app.include_router(tickets_router, prefix="/tickets", tags=["Tickets"])
app.include_router(metrics_router, prefix="/metrics", tags=["Metrics"])
