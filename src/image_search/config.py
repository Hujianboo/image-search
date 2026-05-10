from __future__ import annotations

import tomllib
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

CONFIG_FILENAME = ".image-search.toml"
DEFAULT_DB_FILENAME = ".image-search.db"
DEFAULT_LABELS_FILENAME = "image_names.csv"
DEFAULT_EXTENSIONS = (
    ".jpg",
    ".jpeg",
    ".png",
    ".webp",
    ".gif",
    ".bmp",
    ".avif",
    ".svg",
)
DEFAULT_PROVIDER = "chinese_clip"
DEFAULT_MODEL = "OFA-Sys/chinese-clip-vit-base-patch16"
DEFAULT_DEVICE = "auto"
DEFAULT_BATCH_SIZE = 16
DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 8000
DEFAULT_LIMIT = 8
MAX_LIMIT = 100


@dataclass(frozen=True)
class EmbeddingConfig:
    provider: str = DEFAULT_PROVIDER
    model: str = DEFAULT_MODEL
    device: str = DEFAULT_DEVICE
    batch_size: int = DEFAULT_BATCH_SIZE


@dataclass(frozen=True)
class AppConfig:
    cwd: Path
    db_path: Path
    labels_path: Path
    image_extensions: tuple[str, ...]
    embedding: EmbeddingConfig
    store_backend: str = "sqlite"
    host: str = DEFAULT_HOST
    port: int = DEFAULT_PORT
    limit: int = DEFAULT_LIMIT

    @property
    def config_path(self) -> Path:
        return self.cwd / CONFIG_FILENAME


def default_config(cwd: Path | None = None) -> AppConfig:
    root = (cwd or Path.cwd()).resolve()
    return AppConfig(
        cwd=root,
        db_path=root / DEFAULT_DB_FILENAME,
        labels_path=root / DEFAULT_LABELS_FILENAME,
        image_extensions=DEFAULT_EXTENSIONS,
        embedding=EmbeddingConfig(),
    )


def load_config(
    cwd: Path | None = None,
    *,
    provider: str | None = None,
    model: str | None = None,
    device: str | None = None,
    batch_size: int | None = None,
    db_path: Path | None = None,
    host: str | None = None,
    port: int | None = None,
    limit: int | None = None,
) -> AppConfig:
    config = default_config(cwd)
    path = config.config_path
    if path.exists():
        data = tomllib.loads(path.read_text(encoding="utf-8"))
        config = apply_config_data(config, data, base_dir=path.parent)

    embedding = config.embedding
    if provider is not None:
        embedding = replace(embedding, provider=provider)
    if model is not None:
        embedding = replace(embedding, model=model)
    if device is not None:
        embedding = replace(embedding, device=device)
    if batch_size is not None:
        embedding = replace(embedding, batch_size=max(1, int(batch_size)))

    resolved_limit = config.limit if limit is None else clamp_limit(limit)
    resolved_db = config.db_path if db_path is None else resolve_path(db_path, config.cwd)
    return replace(
        config,
        db_path=resolved_db,
        embedding=embedding,
        host=config.host if host is None else host,
        port=config.port if port is None else int(port),
        limit=resolved_limit,
    )


def apply_config_data(config: AppConfig, data: dict[str, Any], *, base_dir: Path) -> AppConfig:
    db_path = resolve_path(Path(data.get("db_path", config.db_path)), base_dir)
    labels_path = resolve_path(Path(data.get("labels_path", config.labels_path)), base_dir)
    image_extensions = tuple(
        normalize_extension(item)
        for item in data.get("image_extensions", config.image_extensions)
        if str(item).strip()
    )
    embedding_data = data.get("embedding", {})
    embedding = EmbeddingConfig(
        provider=str(embedding_data.get("provider", config.embedding.provider)),
        model=str(embedding_data.get("model", config.embedding.model)),
        device=str(embedding_data.get("device", config.embedding.device)),
        batch_size=max(1, int(embedding_data.get("batch_size", config.embedding.batch_size))),
    )
    return replace(
        config,
        db_path=db_path,
        labels_path=labels_path,
        image_extensions=image_extensions or config.image_extensions,
        embedding=embedding,
        store_backend=str(data.get("store_backend", config.store_backend)),
        host=str(data.get("host", config.host)),
        port=int(data.get("port", config.port)),
        limit=clamp_limit(int(data.get("limit", config.limit))),
    )


def resolve_path(path: Path, base_dir: Path) -> Path:
    return path.expanduser().resolve() if path.is_absolute() else (base_dir / path).resolve()


def normalize_extension(value: str) -> str:
    suffix = value.strip().lower()
    return suffix if suffix.startswith(".") else f".{suffix}"


def clamp_limit(value: int, max_value: int = MAX_LIMIT) -> int:
    return max(1, min(int(value), max_value))


def write_default_config(cwd: Path | None = None, *, overwrite: bool = False) -> Path:
    config = default_config(cwd)
    path = config.config_path
    if path.exists() and not overwrite:
        return path
    path.write_text(render_config(config), encoding="utf-8")
    return path


def render_config(config: AppConfig) -> str:
    extensions = ", ".join(f'"{item}"' for item in config.image_extensions)
    return f"""db_path = "{DEFAULT_DB_FILENAME}"
labels_path = "{DEFAULT_LABELS_FILENAME}"
image_extensions = [{extensions}]
store_backend = "sqlite"
host = "{config.host}"
port = {config.port}
limit = {config.limit}

[embedding]
provider = "{config.embedding.provider}"
model = "{config.embedding.model}"
device = "{config.embedding.device}"
batch_size = {config.embedding.batch_size}
"""


def config_summary(config: AppConfig) -> dict[str, object]:
    return {
        "cwd": str(config.cwd),
        "config_path": str(config.config_path),
        "db_path": str(config.db_path),
        "labels_path": str(config.labels_path),
        "image_extensions": ", ".join(config.image_extensions),
        "embedding_provider": config.embedding.provider,
        "embedding_model": config.embedding.model,
        "embedding_device": config.embedding.device,
        "embedding_batch_size": config.embedding.batch_size,
        "store_backend": config.store_backend,
        "host": config.host,
        "port": config.port,
        "limit": config.limit,
    }
