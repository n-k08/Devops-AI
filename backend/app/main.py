import logging
import uuid

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError
from starlette.exceptions import HTTPException

from app.api.routes import auth, dashboard, health, patches, projects, repositories, tasks
from app.api.routes import settings as settings_routes
from app.core.body_limit import BodyLimitMiddleware
from app.core.config import get_settings

logger = logging.getLogger("devopsai")


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title="DevOpsAI API", version="0.1.0")
    app.add_middleware(BodyLimitMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "Last-Event-ID"],
        expose_headers=["X-Request-ID"],
    )

    @app.middleware("http")
    async def request_context(request: Request, call_next):
        request.state.request_id = str(uuid.uuid4())
        response = await call_next(request)
        response.headers["X-Request-ID"] = request.state.request_id
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Cache-Control"] = "no-store"
        return response

    def error(request: Request, status: int, code: str, message: str, details=None):
        return JSONResponse(
            status_code=status,
            content={
                "error": {"code": code, "message": message, "details": details or []},
                "request_id": getattr(request.state, "request_id", "unknown"),
            },
        )

    @app.exception_handler(HTTPException)
    async def http_error(request, exc):
        detail = exc.detail if isinstance(exc.detail, dict) else {}
        return error(
            request,
            exc.status_code,
            detail.get("code", "http_error"),
            detail.get("message", "The requested operation is unavailable"),
        )

    @app.exception_handler(RequestValidationError)
    async def validation_error(request, exc):
        # Pydantic error inputs may include credentials. Return locations/types only.
        details = [{"location": list(item["loc"]), "type": item["type"]} for item in exc.errors()]
        return error(request, 422, "validation_error", "Please check the submitted fields", details)

    @app.exception_handler(SQLAlchemyError)
    async def database_error(request, exc):
        logger.error("Database operation failed request_id=%s", request.state.request_id)
        return error(
            request, 503, "database_unavailable", "The database is temporarily unavailable"
        )

    @app.exception_handler(Exception)
    async def unexpected_error(request, exc):
        logger.error("Unhandled %s request_id=%s", type(exc).__name__, request.state.request_id)
        return error(request, 500, "internal_error", "An unexpected error occurred")

    app.include_router(health.router, prefix="/api/v1")
    app.include_router(auth.router, prefix="/api/v1")
    app.include_router(projects.router, prefix="/api/v1")
    app.include_router(repositories.router, prefix="/api/v1")
    app.include_router(settings_routes.router, prefix="/api/v1")
    app.include_router(tasks.router, prefix="/api/v1")
    app.include_router(patches.router, prefix="/api/v1")
    app.include_router(dashboard.router, prefix="/api/v1")
    return app


app = create_app()
