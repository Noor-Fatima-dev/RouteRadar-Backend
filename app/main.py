import asyncio
from contextlib import asynccontextmanager

import socketio
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.core.errors import register_error_handlers
from app.realtime.socket import sio
from app.routers import admin, auth, catalog, driver, feedback, subscriptions
from app.tasks.cleanup import run_cleanup_loop


@asynccontextmanager
async def lifespan(app: FastAPI):
    task = asyncio.create_task(run_cleanup_loop())  # deletes old location history
    yield
    task.cancel()


api = FastAPI(title="UET Bus Tracking API", version="0.1.0", lifespan=lifespan)
api.add_middleware(
    CORSMiddleware, allow_origins=settings.cors_list, allow_credentials=True, allow_methods=["*"], allow_headers=["*"],
)
register_error_handlers(api)

for r in (auth.router, catalog.router, subscriptions.router, feedback.router, driver.router, admin.router):
    api.include_router(r)


@api.get("/health", tags=["meta"])
def health():
    """Use this to wake the Render free instance before a demo."""
    return {"status": "ok"}


# Run with: uvicorn app.main:app   (FastAPI + socket.io share one server)
app = socketio.ASGIApp(sio, other_asgi_app=api)
