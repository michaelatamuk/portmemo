"""FastAPI application factory. One app/process; optional MCP ASGI mount supplied by interfaces."""

from __future__ import annotations

from collections.abc import Callable
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from fastapi import FastAPI

from portmemo.api.bootstrap import AppContext, build_context, load_settings
from portmemo.api.errors import install_error_handlers
from portmemo.api.middleware import SecurityMiddleware
from portmemo.api.routes_system import router as system_router
from portmemo.api.routes_transfers import router as transfers_router
from portmemo.api.static import DIST_DIR, register_static
from portmemo.version import __version__


def create_app(
    ctx: AppContext | None = None,
    *,
    mcp_app: Any | None = None,
    mcp_lifespan: Callable[[], Any] | None = None,
    static_dir: Path | None = None,
) -> FastAPI:
    ctx = ctx or build_context(load_settings())

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        if mcp_lifespan is not None:
            async with mcp_lifespan():
                yield
        else:
            yield

    app = FastAPI(
        title="Portmemo",
        version=__version__,
        description="Local context-transfer wizard between AI assistants. Not a memory vault.",
        lifespan=lifespan,
        docs_url="/api/docs",
        redoc_url=None,
        openapi_url="/api/openapi.json",
    )
    app.state.ctx = ctx
    app.state.static_dir = (static_dir or DIST_DIR).resolve()
    app.add_middleware(SecurityMiddleware, settings=ctx.settings)
    install_error_handlers(app)
    app.include_router(system_router)
    app.include_router(transfers_router)
    if mcp_app is not None:
        app.mount("/mcp", mcp_app)
    register_static(app, app.state.static_dir)
    return app


__all__ = ["DIST_DIR", "create_app"]
