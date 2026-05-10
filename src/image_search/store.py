from __future__ import annotations

import array
import json
import math
import sqlite3
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol, Sequence

from .embedding import ProviderDescription
from .scanner import ImageRecord


class StoreCompatibilityError(RuntimeError):
    pass


@dataclass(frozen=True)
class StoredRecord:
    id: str
    filename: str
    abs_path: str
    rel_path: str
    name: str
    tags: str
    source_text: str
    mtime: float
    size: int
    embedding_provider: str
    embedding_model: str
    embedding_dimension: int
    metadata: dict[str, object]
    vector: list[float]

    @property
    def vector_preview(self) -> list[tuple[int, float]]:
        return [(idx, round(value, 4)) for idx, value in enumerate(self.vector) if value != 0.0][:8]


@dataclass(frozen=True)
class SearchHit:
    record: StoredRecord
    score: float


@dataclass(frozen=True)
class StoreStats:
    exists: bool
    count: int
    embedding_provider: str
    embedding_model: str
    embedding_dimension: int


class VectorStore(Protocol):
    def initialize(self) -> None:
        ...

    def reset(self) -> None:
        ...

    def upsert(self, records: Sequence[ImageRecord], vectors: Sequence[Sequence[float]], provider: ProviderDescription) -> None:
        ...

    def search(self, query_vector: Sequence[float], limit: int, provider: ProviderDescription) -> list[SearchHit]:
        ...

    def list_records(self, limit: int, offset: int = 0) -> tuple[list[StoredRecord], int]:
        ...

    def stats(self) -> StoreStats:
        ...


class SQLiteVectorStore:
    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path

    def initialize(self) -> None:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as con:
            con.executescript(
                """
                CREATE TABLE IF NOT EXISTS index_metadata (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS images (
                    id TEXT PRIMARY KEY,
                    filename TEXT NOT NULL,
                    abs_path TEXT NOT NULL,
                    rel_path TEXT NOT NULL UNIQUE,
                    name TEXT NOT NULL,
                    tags TEXT NOT NULL,
                    source_text TEXT NOT NULL,
                    mtime REAL NOT NULL,
                    size INTEGER NOT NULL,
                    embedding_provider TEXT NOT NULL,
                    embedding_model TEXT NOT NULL,
                    embedding_dimension INTEGER NOT NULL,
                    metadata_json TEXT NOT NULL,
                    vector_blob BLOB NOT NULL,
                    updated_at REAL NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_images_rel_path ON images(rel_path);
                """
            )

    def reset(self) -> None:
        self.initialize()
        with self._connect() as con:
            con.execute("DELETE FROM images")
            con.execute("DELETE FROM index_metadata")

    def upsert(self, records: Sequence[ImageRecord], vectors: Sequence[Sequence[float]], provider: ProviderDescription) -> None:
        if len(records) != len(vectors):
            raise ValueError("record/vector length mismatch")
        self.initialize()
        with self._connect() as con:
            self._write_metadata(con, provider)
            rows = []
            now = time.time()
            for record, vector in zip(records, vectors):
                rows.append(
                    (
                        record.id,
                        record.filename,
                        str(record.abs_path),
                        record.rel_path,
                        record.name,
                        record.tags,
                        record.source_text,
                        record.mtime,
                        record.size,
                        provider.provider_id,
                        provider.model_id,
                        len(vector),
                        json.dumps(record.metadata, ensure_ascii=False),
                        vector_to_blob(vector),
                        now,
                    )
                )
            con.executemany(
                """
                INSERT INTO images (
                    id, filename, abs_path, rel_path, name, tags, source_text, mtime, size,
                    embedding_provider, embedding_model, embedding_dimension, metadata_json,
                    vector_blob, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    filename=excluded.filename,
                    abs_path=excluded.abs_path,
                    rel_path=excluded.rel_path,
                    name=excluded.name,
                    tags=excluded.tags,
                    source_text=excluded.source_text,
                    mtime=excluded.mtime,
                    size=excluded.size,
                    embedding_provider=excluded.embedding_provider,
                    embedding_model=excluded.embedding_model,
                    embedding_dimension=excluded.embedding_dimension,
                    metadata_json=excluded.metadata_json,
                    vector_blob=excluded.vector_blob,
                    updated_at=excluded.updated_at
                """,
                rows,
            )

    def search(self, query_vector: Sequence[float], limit: int, provider: ProviderDescription) -> list[SearchHit]:
        if not self.db_path.exists():
            return []
        self._ensure_compatible(provider)
        records, _ = self.list_records(limit=100000, offset=0)
        hits = [SearchHit(record=record, score=cosine_similarity(query_vector, record.vector)) for record in records]
        hits.sort(key=lambda item: item.score, reverse=True)
        return hits[:limit]

    def list_records(self, limit: int, offset: int = 0) -> tuple[list[StoredRecord], int]:
        if not self.db_path.exists():
            return [], 0
        self.initialize()
        with self._connect() as con:
            total = int(con.execute("SELECT COUNT(*) FROM images").fetchone()[0])
            rows = con.execute(
                """
                SELECT id, filename, abs_path, rel_path, name, tags, source_text, mtime, size,
                       embedding_provider, embedding_model, embedding_dimension, metadata_json, vector_blob
                FROM images
                ORDER BY rel_path
                LIMIT ? OFFSET ?
                """,
                (limit, offset),
            ).fetchall()
        return [row_to_record(row) for row in rows], total

    def stats(self) -> StoreStats:
        if not self.db_path.exists():
            return StoreStats(False, 0, "", "", 0)
        self.initialize()
        with self._connect() as con:
            count = int(con.execute("SELECT COUNT(*) FROM images").fetchone()[0])
            metadata = {
                row[0]: row[1]
                for row in con.execute("SELECT key, value FROM index_metadata")
            }
        return StoreStats(
            exists=True,
            count=count,
            embedding_provider=metadata.get("embedding_provider", ""),
            embedding_model=metadata.get("embedding_model", ""),
            embedding_dimension=int(metadata.get("embedding_dimension", "0") or 0),
        )

    def indexed_rel_paths(self) -> set[str]:
        if not self.db_path.exists():
            return set()
        self.initialize()
        with self._connect() as con:
            return {str(row[0]) for row in con.execute("SELECT rel_path FROM images")}

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.db_path)

    def _write_metadata(self, con: sqlite3.Connection, provider: ProviderDescription) -> None:
        values = {
            "store_backend": "sqlite",
            "embedding_provider": provider.provider_id,
            "embedding_model": provider.model_id,
            "embedding_dimension": str(provider.dimension),
            "updated_at": str(time.time()),
        }
        con.executemany(
            "INSERT INTO index_metadata(key, value) VALUES(?, ?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
            values.items(),
        )

    def _ensure_compatible(self, provider: ProviderDescription) -> None:
        stats = self.stats()
        if not stats.exists or stats.count == 0:
            return
        if (
            stats.embedding_provider != provider.provider_id
            or stats.embedding_model != provider.model_id
            or stats.embedding_dimension != provider.dimension
        ):
            raise StoreCompatibilityError(
                "Current embedding configuration does not match the existing index. "
                "Run `image-search index` to rebuild it."
            )


def vector_to_blob(vector: Sequence[float]) -> bytes:
    values = array.array("f", [float(item) for item in vector])
    return values.tobytes()


def blob_to_vector(blob: bytes) -> list[float]:
    values = array.array("f")
    values.frombytes(blob)
    return [float(item) for item in values]


def row_to_record(row: tuple[object, ...]) -> StoredRecord:
    return StoredRecord(
        id=str(row[0]),
        filename=str(row[1]),
        abs_path=str(row[2]),
        rel_path=str(row[3]),
        name=str(row[4]),
        tags=str(row[5]),
        source_text=str(row[6]),
        mtime=float(row[7]),
        size=int(row[8]),
        embedding_provider=str(row[9]),
        embedding_model=str(row[10]),
        embedding_dimension=int(row[11]),
        metadata=json.loads(str(row[12])),
        vector=blob_to_vector(bytes(row[13])),
    )


def cosine_similarity(left: Sequence[float], right: Sequence[float]) -> float:
    length = min(len(left), len(right))
    if length == 0:
        return 0.0
    dot = sum(float(left[index]) * float(right[index]) for index in range(length))
    left_norm = math.sqrt(sum(float(value) * float(value) for value in left[:length]))
    right_norm = math.sqrt(sum(float(value) * float(value) for value in right[:length]))
    if left_norm == 0.0 or right_norm == 0.0:
        return 0.0
    return dot / (left_norm * right_norm)
