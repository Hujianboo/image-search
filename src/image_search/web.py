from __future__ import annotations

import mimetypes
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import FileResponse, HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates

from .config import AppConfig, clamp_limit
from .embedding import EmbeddingError, create_provider
from .indexing import index_current_directory
from .scanner import scan_current_dir
from .search import search_current_directory
from .store import SQLiteVectorStore, StoreCompatibilityError

TEMPLATE_DIR = Path(__file__).with_name("templates")


def create_app(config: AppConfig) -> FastAPI:
    app = FastAPI(title="image-search admin console")
    templates = Jinja2Templates(directory=str(TEMPLATE_DIR))

    @app.get("/", response_class=HTMLResponse)
    def home(request: Request) -> HTMLResponse:
        store = SQLiteVectorStore(config.db_path)
        stats = store.stats()
        provider_description = create_provider(config.embedding).describe()
        image_count = len(scan_current_dir(config.cwd, config.image_extensions, config.labels_path))
        return templates.TemplateResponse(
            request,
            "home.html",
            {
                "request": request,
                "config": config,
                "stats": stats,
                "provider": provider_description,
                "image_count": image_count,
            },
        )

    @app.get("/browse", response_class=HTMLResponse)
    def browse(request: Request, limit: int = Query(20, ge=1), page: int = Query(1, ge=1)) -> HTMLResponse:
        resolved_limit = clamp_limit(limit)
        offset = (page - 1) * resolved_limit
        store = SQLiteVectorStore(config.db_path)
        indexed = store.indexed_rel_paths()
        records, total = store.list_records(resolved_limit, offset)
        images = scan_current_dir(config.cwd, config.image_extensions, config.labels_path)
        return templates.TemplateResponse(
            request,
            "browse.html",
            {
                "request": request,
                "config": config,
                "records": records,
                "total": total,
                "images": images,
                "indexed": indexed,
                "page": page,
                "limit": resolved_limit,
            },
        )

    @app.get("/search", response_class=HTMLResponse)
    def search(request: Request, q: str = "", limit: int = Query(8, ge=1)) -> HTMLResponse:
        resolved_limit = clamp_limit(limit)
        results = []
        error = ""
        if q.strip():
            try:
                results = search_current_directory(config, q, limit=resolved_limit)
            except (EmbeddingError, StoreCompatibilityError) as exc:
                error = str(exc)
        return templates.TemplateResponse(
            request,
            "search.html",
            {
                "request": request,
                "config": config,
                "query": q,
                "limit": resolved_limit,
                "results": results,
                "error": error,
            },
        )

    @app.get("/config", response_class=HTMLResponse)
    def config_page(request: Request) -> HTMLResponse:
        return templates.TemplateResponse(request, "config.html", {"request": request, "config": config})

    @app.post("/reindex")
    def reindex() -> RedirectResponse:
        index_current_directory(config, reset=True)
        return RedirectResponse("/", status_code=303)

    @app.get("/image")
    def image(path: str) -> FileResponse:
        target = resolve_preview_path(config.cwd, path)
        content_type = mimetypes.guess_type(target.name)[0] or "application/octet-stream"
        return FileResponse(target, media_type=content_type)

    return app


def resolve_preview_path(cwd: Path, rel_path: str) -> Path:
    if not rel_path or "/" in rel_path.strip("/") or "\\" in rel_path:
        raise HTTPException(status_code=400, detail="Only current-directory image files can be previewed.")
    target = (cwd / rel_path).resolve()
    try:
        target.relative_to(cwd.resolve())
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Path escapes current directory.") from exc
    if not target.is_file():
        raise HTTPException(status_code=404, detail="Image not found.")
    return target


def run_server(config: AppConfig) -> None:
    import uvicorn

    app = create_app(config)
    print(f"Serving on http://{config.host}:{config.port}")
    print(f"Directory: {config.cwd}")
    print(f"SQLite DB: {config.db_path}")
    uvicorn.run(app, host=config.host, port=config.port)
