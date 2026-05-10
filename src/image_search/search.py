from __future__ import annotations

from dataclasses import dataclass
from urllib.parse import urlencode

from .config import AppConfig, clamp_limit
from .embedding import create_provider
from .store import SQLiteVectorStore


@dataclass(frozen=True)
class SearchResult:
    id: str
    score: float
    filename: str
    path: str
    rel_path: str
    name: str
    tags: str
    source_text: str


def search_current_directory(config: AppConfig, query: str, *, limit: int | None = None) -> list[SearchResult]:
    resolved_limit = clamp_limit(limit or config.limit)
    if not query.strip():
        return []
    provider = create_provider(config.embedding)
    description = provider.describe()
    if not description.installed:
        from .embedding import MissingDependencyError

        raise MissingDependencyError(description.install_hint or description.description)
    query_vector = provider.embed_texts([query])[0]
    store = SQLiteVectorStore(config.db_path)
    hits = store.search(query_vector, resolved_limit, description)
    return [
        SearchResult(
            id=hit.record.id,
            score=hit.score,
            filename=hit.record.filename,
            path=hit.record.abs_path,
            rel_path=hit.record.rel_path,
            name=hit.record.name,
            tags=hit.record.tags,
            source_text=hit.record.source_text,
        )
        for hit in hits
    ]


def result_to_dict(result: SearchResult) -> dict[str, object]:
    return {
        "id": result.id,
        "score": result.score,
        "filename": result.filename,
        "path": result.path,
        "rel_path": result.rel_path,
        "name": result.name,
        "tags": result.tags,
        "source_text": result.source_text,
    }


def search_url(config: AppConfig, query: str, *, limit: int | None = None) -> str:
    params = urlencode({"q": query, "limit": clamp_limit(limit or config.limit)})
    return f"http://{config.host}:{config.port}/search?{params}"
