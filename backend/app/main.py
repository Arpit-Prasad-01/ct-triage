from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .api.routes import pipeline_error_handler, router
from .config import get_settings
from .errors import PipelineError
from .auth import router as auth_router, guard


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title="CT Triage API", version="p3-api")
    origins = ["http://localhost:5173", "https://ct-triage.vercel.app"]
    app.middleware("http")(guard)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.add_exception_handler(PipelineError, pipeline_error_handler)
    app.include_router(auth_router, prefix="/api/v1")
    app.include_router(router)
    app.include_router(router, prefix="/api/v1")
    return app


app = create_app()
