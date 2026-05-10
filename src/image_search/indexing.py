from __future__ import annotations

from dataclasses import dataclass

from .config import AppConfig
from .embedding import create_provider
from .scanner import scan_current_dir
from .store import SQLiteVectorStore


@dataclass(frozen=True)
class IndexResult:
    indexed: int
    scanned: int
    db_path: str
    provider: str
    model: str
    dimension: int


def index_current_directory(config: AppConfig, *, reset: bool = True) -> IndexResult:
    provider = create_provider(config.embedding)
    description = provider.describe()
    if not description.installed:
        from .embedding import MissingDependencyError

        raise MissingDependencyError(description.install_hint or description.description)
    records = scan_current_dir(config.cwd, config.image_extensions, config.labels_path)
    store = SQLiteVectorStore(config.db_path)
    if reset:
        store.reset()
    else:
        store.initialize()
    if not records:
        return IndexResult(0, 0, str(config.db_path), description.provider_id, description.model_id, description.dimension)
    vectors = provider.embed_images(records)
    store.upsert(records, vectors, description)
    return IndexResult(
        indexed=len(records),
        scanned=len(records),
        db_path=str(config.db_path),
        provider=description.provider_id,
        model=description.model_id,
        dimension=description.dimension,
    )
