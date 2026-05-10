from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Sequence

from ..config import DEFAULT_MODEL, EmbeddingConfig
from ..embedding import MissingDependencyError, ProviderDescription
from ..scanner import ImageRecord

INSTALL_HINT = "Install the Chinese-CLIP extra, for example: uv sync --extra chinese-clip"


@dataclass
class ChineseClipProvider:
    config: EmbeddingConfig
    provider_id: str = "chinese_clip"
    dimension: int = 512

    def __post_init__(self) -> None:
        self.model_id = self.config.model or DEFAULT_MODEL
        self._model: Any | None = None
        self._processor: Any | None = None
        self._torch: Any | None = None
        self._device = self.config.device

    def embed_images(self, records: Sequence[ImageRecord]) -> list[list[float]]:
        model, processor, torch, device = self._load()
        from PIL import Image

        vectors: list[list[float]] = []
        for start in range(0, len(records), self.config.batch_size):
            batch = records[start : start + self.config.batch_size]
            images = [Image.open(record.abs_path).convert("RGB") for record in batch]
            inputs = processor(images=images, return_tensors="pt", padding=True)
            inputs = {key: value.to(device) for key, value in inputs.items()}
            with torch.no_grad():
                output = model.get_image_features(**inputs)
                output = output / output.norm(dim=-1, keepdim=True)
            vectors.extend(output.detach().cpu().float().tolist())
            for image in images:
                image.close()
        return vectors

    def embed_texts(self, texts: Sequence[str]) -> list[list[float]]:
        model, processor, torch, device = self._load()
        vectors: list[list[float]] = []
        for start in range(0, len(texts), self.config.batch_size):
            batch = list(texts[start : start + self.config.batch_size])
            inputs = processor(text=batch, return_tensors="pt", padding=True)
            inputs = {key: value.to(device) for key, value in inputs.items()}
            with torch.no_grad():
                output = model.get_text_features(**inputs)
                output = output / output.norm(dim=-1, keepdim=True)
            vectors.extend(output.detach().cpu().float().tolist())
        return vectors

    def describe(self) -> ProviderDescription:
        installed = _has_dependencies()
        device = self._resolve_device(raise_on_unavailable=False) if installed else self.config.device
        return ProviderDescription(
            provider_id=self.provider_id,
            model_id=self.model_id,
            dimension=self.dimension,
            modalities=("image", "text"),
            device=device,
            installed=installed,
            description="OFA-Sys Chinese-CLIP provider for Chinese-first image/text semantic search.",
            install_hint="" if installed else INSTALL_HINT,
        )

    def _load(self) -> tuple[Any, Any, Any, str]:
        if self._model is not None and self._processor is not None and self._torch is not None:
            return self._model, self._processor, self._torch, self._device
        try:
            import torch
            from transformers import ChineseCLIPModel, ChineseCLIPProcessor
        except Exception as exc:  # pragma: no cover - depends on optional packages
            raise MissingDependencyError(f"Chinese-CLIP dependencies are not installed. {INSTALL_HINT}") from exc

        device = self._resolve_device(torch_module=torch)
        self._processor = ChineseCLIPProcessor.from_pretrained(self.model_id)
        self._model = ChineseCLIPModel.from_pretrained(self.model_id).to(device)
        self._model.eval()
        self._torch = torch
        self._device = device
        return self._model, self._processor, self._torch, self._device

    def _resolve_device(self, torch_module: Any | None = None, *, raise_on_unavailable: bool = True) -> str:
        requested = self.config.device
        if requested == "cpu":
            return "cpu"
        if torch_module is None:
            try:
                import torch as torch_module
            except Exception:
                return requested
        if requested == "auto":
            if getattr(torch_module.backends, "mps", None) and torch_module.backends.mps.is_available():
                return "mps"
            if torch_module.cuda.is_available():
                return "cuda"
            return "cpu"
        if requested == "mps" and getattr(torch_module.backends, "mps", None) and torch_module.backends.mps.is_available():
            return "mps"
        if requested == "cuda" and torch_module.cuda.is_available():
            return "cuda"
        if raise_on_unavailable:
            raise MissingDependencyError(f"Embedding device '{requested}' is not available. Use device='auto' or 'cpu'.")
        return requested


def _has_dependencies() -> bool:
    try:
        import PIL  # noqa: F401
        import torch  # noqa: F401
        from transformers import ChineseCLIPModel, ChineseCLIPProcessor  # noqa: F401
    except Exception:
        return False
    return True


def create_chinese_clip_provider(config: EmbeddingConfig) -> ChineseClipProvider:
    return ChineseClipProvider(config=config)
