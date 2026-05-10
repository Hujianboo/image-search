from __future__ import annotations

import json
import subprocess
import sys
import time
import webbrowser
from pathlib import Path

import typer

from .config import config_summary, load_config, write_default_config
from .embedding import EmbeddingError, describe_providers
from .indexing import index_current_directory
from .scanner import scan_current_dir
from .search import result_to_dict, search_current_directory, search_url
from .store import SQLiteVectorStore, StoreCompatibilityError
from .web import run_server

app = typer.Typer(help="Local current-directory image search.")
config_app = typer.Typer(help="Manage local image-search configuration.")
app.add_typer(config_app, name="config")


@app.command()
def index(
    provider: str | None = typer.Option(None, help="Embedding provider override."),
    model: str | None = typer.Option(None, help="Embedding model override."),
    device: str | None = typer.Option(None, help="Embedding device override."),
    append: bool = typer.Option(False, help="Append instead of resetting the SQLite index."),
) -> None:
    """Index direct image files in the current directory."""
    config = load_config(provider=provider, model=model, device=device)
    try:
        result = index_current_directory(config, reset=not append)
    except EmbeddingError as exc:
        raise typer.Exit(_error(str(exc))) from exc
    typer.echo(
        f"Indexed {result.indexed}/{result.scanned} images into {result.db_path} "
        f"({result.provider}:{result.model}, {result.dimension} dims)"
    )


@app.command()
def search(
    query: str,
    limit: int = typer.Option(None, help="Maximum result count."),
    open_results: bool = typer.Option(False, "--open", help="Open the local web result page."),
    provider: str | None = typer.Option(None, help="Embedding provider override."),
    model: str | None = typer.Option(None, help="Embedding model override."),
    device: str | None = typer.Option(None, help="Embedding device override."),
) -> None:
    """Search indexed images in the current directory."""
    config = load_config(provider=provider, model=model, device=device, limit=limit)
    try:
        results = search_current_directory(config, query, limit=config.limit)
    except (EmbeddingError, StoreCompatibilityError) as exc:
        raise typer.Exit(_error(str(exc))) from exc
    typer.echo(json.dumps([result_to_dict(item) for item in results], ensure_ascii=False, indent=2))
    if open_results:
        url = search_url(config, query, limit=config.limit)
        ensure_server_for_open(config)
        typer.echo(f"Search results: {url}")
        try:
            webbrowser.open(url)
        except Exception:
            pass


@app.command()
def browse(limit: int = typer.Option(20), offset: int = typer.Option(0)) -> None:
    """List indexed records and vector summaries."""
    config = load_config()
    store = SQLiteVectorStore(config.db_path)
    records, total = store.list_records(limit, offset)
    if not records:
        typer.echo(f"No index records in {config.db_path}. Run `image-search index` first.")
        return
    payload = [
        {
            "id": record.id,
            "filename": record.filename,
            "rel_path": record.rel_path,
            "metadata": record.metadata,
            "embedding_provider": record.embedding_provider,
            "embedding_model": record.embedding_model,
            "vector_dim": record.embedding_dimension,
            "vector_preview": record.vector_preview,
        }
        for record in records
    ]
    typer.echo(json.dumps({"total": total, "records": payload}, ensure_ascii=False, indent=2))


@app.command()
def doctor() -> None:
    """Report current-directory image-search health."""
    config = load_config()
    images = scan_current_dir(config.cwd, config.image_extensions, config.labels_path)
    store = SQLiteVectorStore(config.db_path)
    stats = store.stats()
    provider = describe_providers(config.embedding)[0]
    payload = {
        "cwd": str(config.cwd),
        "image_count": len(images),
        "db_path": str(config.db_path),
        "db_exists": config.db_path.exists(),
        "index_count": stats.count,
        "store_backend": "sqlite",
        "embedding_provider": config.embedding.provider,
        "embedding_model": config.embedding.model,
        "embedding_dimension": provider.dimension,
        "embedding_device": provider.device,
        "embedding_installed": provider.installed,
        "suggestion": "Run `image-search index`." if images and not stats.exists else "",
    }
    typer.echo(json.dumps(payload, ensure_ascii=False, indent=2))


@app.command()
def serve(
    host: str | None = typer.Option(None),
    port: int | None = typer.Option(None),
    provider: str | None = typer.Option(None),
    model: str | None = typer.Option(None),
    device: str | None = typer.Option(None),
) -> None:
    """Start the local admin console."""
    config = load_config(host=host, port=port, provider=provider, model=model, device=device)
    run_server(config)


@config_app.command("init")
def config_init(overwrite: bool = typer.Option(False, help="Overwrite existing config.")) -> None:
    path = write_default_config(overwrite=overwrite)
    typer.echo(f"Config: {path}")


@config_app.command("show")
def config_show() -> None:
    typer.echo(json.dumps(config_summary(load_config()), ensure_ascii=False, indent=2))


@config_app.command("providers")
def config_providers() -> None:
    descriptions = describe_providers()
    typer.echo(json.dumps([description.__dict__ for description in descriptions], ensure_ascii=False, indent=2))


def ensure_server_for_open(config) -> None:
    import urllib.request

    root_url = f"http://{config.host}:{config.port}/"
    try:
        urllib.request.urlopen(root_url, timeout=0.3).close()
        return
    except Exception:
        pass
    subprocess.Popen(
        [sys.executable, "-m", "image_search.cli", "serve", "--host", config.host, "--port", str(config.port)],
        cwd=str(config.cwd),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    time.sleep(0.8)


def _error(message: str) -> int:
    typer.echo(message, err=True)
    return 1


def main(argv: list[str] | None = None) -> None:
    if argv is None:
        app()
    else:
        app(prog_name="image-search", args=argv)


if __name__ == "__main__":
    app()
