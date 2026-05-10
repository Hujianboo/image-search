from __future__ import annotations

import hashlib
import math
import re
from dataclasses import dataclass
from typing import Iterable, Sequence

from ..config import EmbeddingConfig
from ..embedding import ProviderDescription
from ..scanner import ImageRecord


@dataclass
class MetadataProvider:
    config: EmbeddingConfig
    provider_id: str = "metadata"
    model_id: str = "metadata-ngram-v1"
    dimension: int = 1024

    def embed_images(self, records: Sequence[ImageRecord]) -> list[list[float]]:
        return [self._encode(record.source_text) for record in records]

    def embed_texts(self, texts: Sequence[str]) -> list[list[float]]:
        return [self._encode(text) for text in texts]

    def describe(self) -> ProviderDescription:
        return ProviderDescription(
            provider_id=self.provider_id,
            model_id=self.model_id,
            dimension=self.dimension,
            modalities=("image_metadata", "text"),
            device="cpu",
            installed=True,
            description="Lightweight fallback using filenames and labels only; not image-content semantic search.",
        )

    def _encode(self, text: str) -> list[float]:
        vector = [0.0] * self.dimension
        grams = list(iter_features(normalize_text(text)))
        if not grams:
            grams = [("empty", 1.0)]
        for feature, weight in grams:
            digest = hashlib.blake2b(feature.encode("utf-8"), digest_size=8).digest()
            index = int.from_bytes(digest[:4], "little") % self.dimension
            vector[index] += weight
        norm = math.sqrt(sum(value * value for value in vector)) or 1.0
        return [value / norm for value in vector]


def create_metadata_provider(config: EmbeddingConfig) -> MetadataProvider:
    return MetadataProvider(config=config)


def normalize_text(text: str) -> str:
    text = text.lower()
    text = re.sub(r"[_\-.]+", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def iter_features(text: str) -> Iterable[tuple[str, float]]:
    compact = re.sub(r"\s+", "", text)
    for token in text.split():
        yield f"tok:{token}", 2.0
        if len(token) > 1:
            yield f"prefix:{token[:3]}", 1.2
            yield f"suffix:{token[-3:]}", 1.2
    for size in (2, 3, 4):
        weight = 3.0 if size == 2 else 1.5 if size == 3 else 1.0
        for start in range(max(0, len(compact) - size + 1)):
            yield f"gram{size}:{compact[start:start + size]}", weight
