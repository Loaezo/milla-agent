from fastapi import FastAPI
from backend import APP_NAME, APP_VERSION
from backend.core.config import Settings
from backend.core.logging import setup_logging
from backend.router.health import router as health_router
from backend.router.chat.endpoints import router as chat_router


def register_app() -> FastAPI:
    settings = Settings()
    setup_logging(level=settings.log_level)
    app = FastAPI(title=APP_NAME, version=APP_VERSION)
    register_router(app)
    return app


def register_router(app: FastAPI) -> None:
    app.include_router(health_router)
    app.include_router(chat_router)
