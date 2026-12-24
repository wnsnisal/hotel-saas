from typing import Annotated

from fastapi import Depends, FastAPI
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.errors import register_error_handlers
from app.core.request_id import request_id_middleware


def create_app() -> FastAPI:
    """Build the FastAPI app. Tests call this to get a fresh app of their own."""
    app = FastAPI(title="Hotel SaaS API")

    app.middleware("http")(request_id_middleware)
    register_error_handlers(app)

    @app.get("/api/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/api/health/db")
    def health_db(db: Annotated[Session, Depends(get_db)]) -> dict[str, str]:
        db.execute(text("SELECT 1"))
        return {"database": "ok"}

    return app


app = create_app()
