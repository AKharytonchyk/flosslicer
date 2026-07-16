"""FastAPI application factory."""

from __future__ import annotations

import os
from pathlib import Path

from fastapi import FastAPI

from .. import __version__
from .routes import router


def create_app() -> FastAPI:
    app = FastAPI(title="flosslicer", version=__version__)
    app.include_router(router)  # /api/* is matched before the static mount below

    # Optionally serve a prebuilt frontend from the same origin (used by the Docker
    # image): set FLOSSLICER_STATIC to the built `dist/` directory. In local dev the
    # Vite server handles the UI, so this stays unset and the app is API-only.
    static_dir = os.environ.get("FLOSSLICER_STATIC")
    if static_dir and Path(static_dir).is_dir():
        from fastapi.staticfiles import StaticFiles

        app.mount("/", StaticFiles(directory=static_dir, html=True), name="static")
    return app


app = create_app()
