# backend/apps/api/main.py

import logging
import os

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from pdf_summarizer.domain.exceptions import DocumentNotFoundError, DomainError
from pdf_summarizer.presentation.api.v1.routes import router
from pdf_summarizer.shared.errors import (
    AINotConfiguredError,
    AIQuotaError,
    ApplicationError,
)

DEFAULT_CORS_ORIGINS = "http://localhost:5173"

ERROR_STATUS: dict[type[Exception], int] = {
    DocumentNotFoundError: 404,
    DomainError: 422,
    AINotConfiguredError: 503,
    AIQuotaError: 429,
    ApplicationError: 502,
}


def _cors_origins() -> list[str]:
    raw = os.getenv("CORS_ORIGINS", DEFAULT_CORS_ORIGINS)
    return [origin.strip() for origin in raw.split(",") if origin.strip()]


async def _handle_error(_: Request, exc: Exception) -> JSONResponse:
    status = next(ERROR_STATUS[kind] for kind in type(exc).__mro__ if kind in ERROR_STATUS)
    return JSONResponse(status_code=status, content={"detail": str(exc)})


def create_app() -> FastAPI:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s:     %(message)s")
    # Its request lines add nothing to ours.
    logging.getLogger("httpx").setLevel(logging.WARNING)

    app = FastAPI(
        title="Marge API",
        version="0.1.0",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=_cors_origins(),
        allow_methods=["GET", "POST"],
        allow_headers=["*"],
    )

    app.add_exception_handler(DomainError, _handle_error)
    app.add_exception_handler(ApplicationError, _handle_error)

    app.include_router(router)

    return app


app = create_app()


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "apps.api.main:app",
        host=os.getenv("API_HOST", "127.0.0.1"),
        port=int(os.getenv("API_PORT", "8000")),
        reload=True,
    )
