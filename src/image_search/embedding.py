from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Protocol, Sequence

from .config import DEFAULT_MODEL, EmbeddingConfig
from .scanner import ImageRecord


class EmbeddingError(RuntimeError):
    pass


class UnknownProviderError(EmbeddingError):
    pass


class MissingDependencyError(EmbeddingError):
    pass


@dataclass(frozen=True)
class ProviderDescription:
    provider_id: str
    model_id: str
    dimension: int
    modalities: tuple[str, ...]
    device: str
    installed: bool
    description: str
    install_hint: str = ""


class EmbeddingProvider(Protocol):
    provider_id: str
    model_id: str
    dimension: int

    def embed_images(self, records: Sequence[ImageRecord]) -> list[list[float]]:
        ...

    def embed_texts(self, texts: Sequence[str]) -> list[list[float]]:
        ...

    def describe(self) -> ProviderDescription:
        ...


ProviderFactory = Callable[[EmbeddingConfig], EmbeddingProvider]
_REGISTRY: dict[str, ProviderFactory] = {}


def register_provider(provider_id: str, factory: ProviderFactory) -> None:
    _REGISTRY[provider_id] = factory


def registered_provider_ids() -> list[str]:
    return sorted(_REGISTRY)


def create_provider(config: EmbeddingConfig) -> EmbeddingProvider:
    try:
        factory = _REGISTRY[config.provider]
    except KeyError as exc:
        available = ", ".join(registered_provider_ids()) or "(none)"
        raise UnknownProviderError(f"Unsupported embedding provider '{config.provider}'. Available: {available}") from exc
    provider = factory(config)
    if config.model and provider.model_id != config.model:
        # Providers may normalize aliases in the future; for now keep model identity strict.
        if not provider_accepts_model(provider, config.model):
            raise EmbeddingError(
                f"Provider '{config.provider}' does not support model '{config.model}'. "
                f"Default model: {provider.model_id}"
            )
    return provider


def provider_accepts_model(provider: EmbeddingProvider, model: str) -> bool:
    return provider.model_id == model


def describe_providers(config: EmbeddingConfig | None = None) -> list[ProviderDescription]:
    descriptions: list[ProviderDescription] = []
    for provider_id in registered_provider_ids():
        default_model = DEFAULT_MODEL if provider_id == "chinese_clip" else ""
        base = config or EmbeddingConfig(provider=provider_id, model=default_model)
        provider_config = EmbeddingConfig(
            provider=provider_id,
            model=base.model if base.provider == provider_id else "",
            device=base.device,
            batch_size=base.batch_size,
        )
        try:
            descriptions.append(_REGISTRY[provider_id](provider_config).describe())
        except EmbeddingError as exc:
            descriptions.append(
                ProviderDescription(
                    provider_id=provider_id,
                    model_id=provider_config.model or "",
                    dimension=0,
                    modalities=(),
                    device=provider_config.device,
                    installed=False,
                    description=str(exc),
                )
            )
    return descriptions


def normalize_vector(vector: Sequence[float]) -> list[float]:
    import math

    norm = math.sqrt(sum(float(value) * float(value) for value in vector))
    if norm == 0.0:
        return [0.0 for _ in vector]
    return [float(value) / norm for value in vector]


def load_builtin_providers() -> None:
    from .embeddings.chinese_clip import create_chinese_clip_provider
    from .embeddings.metadata import create_metadata_provider
    from .embeddings.placeholders import create_open_clip_provider, create_siglip_provider

    register_provider("chinese_clip", create_chinese_clip_provider)
    register_provider("metadata", create_metadata_provider)
    register_provider("open_clip", create_open_clip_provider)
    register_provider("siglip", create_siglip_provider)


load_builtin_providers()
