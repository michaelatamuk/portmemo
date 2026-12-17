"""Serve the built PWA shell and build-hashed static assets; SPA fallback for non-API GETs."""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse, HTMLResponse, Response

DIST_DIR = Path(__file__).resolve().parent / "static" / "dist"


def _safe_file(dist: Path, relative: str) -> Path | None:
    candidate = (dist / relative).resolve()
    try:
        candidate.relative_to(dist.resolve())
    except ValueError:
        return None
    if not candidate.is_file():
        return None
    return candidate


def register_static(app: FastAPI, static_dir: Path | None = None) -> None:
    dist = (static_dir or DIST_DIR).resolve()

    @app.get("/{full_path:path}", include_in_schema=False)
    def spa(full_path: str) -> Response:
        if full_path.startswith("api/") or full_path == "api":
            return JSONResponse({"error": {"code": "not_found", "message": "Not found.", "details": {}}}, status_code=404)
        index = dist / "index.html"
        if not index.is_file():
            return HTMLResponse(
                "<!doctype html><html><body style='font-family:system-ui;padding:2rem'><h1>Portmemo API is running</h1>"
                "<p>The web UI has not been built yet. Run <code>npm.cmd ci &amp;&amp; npm.cmd run build</code> in <code>web/</code>, then reload.</p>"
                "</body></html>",
                status_code=200,
            )
        if full_path:
            target = _safe_file(dist, full_path)
            if target is not None:
                cache = "public, max-age=31536000, immutable" if full_path.startswith("assets/") else "no-cache"
                return FileResponse(target, headers={"Cache-Control": cache})
            if "." in full_path.rsplit("/", 1)[-1]:
                return JSONResponse({"error": {"code": "not_found", "message": "Not found.", "details": {}}}, status_code=404)
        return FileResponse(index, media_type="text/html; charset=utf-8", headers={"Cache-Control": "no-cache"})


from fastapi.responses import JSONResponse  # noqa: E402  (kept near its only use for readability)
