from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.routers import (
    admin,
    approvals,
    contact,
    directory,
    events,
    galleries,
    posts,
    profiles,
)


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="JNVP Palair Alumni Association API",
        version="1.0.0",
        description="Zero-cost FastAPI backend for JNVP Palair Khammam Alumni Association",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/health", tags=["system"])
    def health() -> dict[str, str]:
        return {"status": "ok", "service": "jnvp-alumni-backend"}

    app.include_router(profiles.router)
    app.include_router(directory.router)
    app.include_router(approvals.router)
    app.include_router(events.router)
    app.include_router(posts.router)
    app.include_router(galleries.router)
    app.include_router(contact.router)
    app.include_router(admin.router)

    return app


app = create_app()
