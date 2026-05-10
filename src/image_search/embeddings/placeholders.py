from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

from ..config import EmbeddingConfig
from ..embedding import MissingDependencyError, ProviderDescription
from ..scanner import ImageRecord


@dataclass
class PlaceholderProvider:
    config: EmbeddingConfig
    provider_id: str
    model_id: str
    description: str
    install_hint: str
    dimension: int = 0

    def embed_images(self, records: Sequence[ImageRecord]) -> list[list[float]]:
        raise MissingDependencyError(self.install_hint)

    def embed_texts(self, texts: Sequence[str]) -> list[list[float]]:
        raise MissingDependencyError(self.install_hint)

    def describe(self) -> ProviderDescription:
        return ProviderDescription(
            provider_id=self.provider_id,
            model_id=self.model_id,
            dimension=self.dimension,
            modalities=("image", "text"),
            device=self.config.device,
            installed=False,
            description=self.description,
            install_hint=self.install_hint,
        )


def create_open_clip_provider(config: EmbeddingConfig) -> PlaceholderProvider:
    return PlaceholderProvider(
        config=config,
        provider_id="open_clip",
        model_id=config.model or "ViT-B-32/openai",
        description="Reserved provider entry for OpenCLIP models.",
        install_hint="OpenCLIP provider is reserved for a future implementation.",
    )


def create_siglip_provider(config: EmbeddingConfig) -> PlaceholderProvider:
    return PlaceholderProvider(
        config=config,
        provider_id="siglip",
        model_id=config.model or "google/siglip-base-patch16-224",
        description="Reserved provider entry for SigLIP models.",
        install_hint="SigLIP provider is reserved for a future implementation.",
    )
