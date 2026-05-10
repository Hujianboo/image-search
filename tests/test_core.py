from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from image_search.config import EmbeddingConfig, default_config, load_config
from image_search.embedding import create_provider
from image_search.scanner import scan_current_dir
from image_search.search import search_url
from image_search.store import SQLiteVectorStore
from image_search.web import create_app, resolve_preview_path


class CoreTests(unittest.TestCase):
    def test_scanner_only_reads_current_directory_images(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "beach.jpg").write_bytes(b"jpg")
            (root / "notes.txt").write_text("nope", encoding="utf-8")
            (root / "nested").mkdir()
            (root / "nested" / "camera.jpg").write_bytes(b"jpg")
            records = scan_current_dir(root, (".jpg",), None)
            self.assertEqual([record.rel_path for record in records], ["beach.jpg"])

    def test_metadata_provider_and_sqlite_store_search(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "summer-beach.jpg").write_bytes(b"jpg")
            records = scan_current_dir(root, (".jpg",), None)
            provider = create_provider(EmbeddingConfig(provider="metadata", model="metadata-ngram-v1"))
            vectors = provider.embed_images(records)
            store = SQLiteVectorStore(root / ".image-search.db")
            store.reset()
            store.upsert(records, vectors, provider.describe())
            hits = store.search(provider.embed_texts(["summer beach"])[0], 5, provider.describe())
            self.assertEqual(len(hits), 1)
            self.assertEqual(hits[0].record.rel_path, "summer-beach.jpg")
            self.assertEqual(store.stats().embedding_provider, "metadata")
            store.reset()
            self.assertEqual(store.stats().count, 0)

    def test_default_config_uses_sqlite_and_chinese_clip(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            config = default_config(Path(tmp))
            self.assertEqual(config.store_backend, "sqlite")
            self.assertEqual(config.embedding.provider, "chinese_clip")
            self.assertEqual(config.db_path.name, ".image-search.db")

    def test_config_file_relative_paths_resolve_from_config_dir(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / ".image-search.toml").write_text(
                'db_path = "local.db"\nlimit = 20\n[embedding]\nprovider = "metadata"\nmodel = "metadata-ngram-v1"\n',
                encoding="utf-8",
            )
            config = load_config(root, limit=5)
            self.assertEqual(config.db_path, (root / "local.db").resolve())
            self.assertEqual(config.limit, 5)
            self.assertEqual(config.embedding.provider, "metadata")

    def test_preview_path_rejects_subdirectories_and_escape(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "ok.jpg").write_bytes(b"jpg")
            self.assertEqual(resolve_preview_path(root, "ok.jpg"), root.resolve() / "ok.jpg")
            with self.assertRaises(Exception):
                resolve_preview_path(root, "nested/no.jpg")
            with self.assertRaises(Exception):
                resolve_preview_path(root, "../no.jpg")

    def test_search_url_and_page(self) -> None:
        from fastapi.testclient import TestClient

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "summer-beach.jpg").write_bytes(b"jpg")
            config = load_config(
                root,
                provider="metadata",
                model="metadata-ngram-v1",
                port=8123,
            )
            records = scan_current_dir(root, (".jpg",), None)
            provider = create_provider(config.embedding)
            store = SQLiteVectorStore(config.db_path)
            store.reset()
            store.upsert(records, provider.embed_images(records), provider.describe())
            self.assertIn("q=%E6%B5%B7%E8%BE%B9", search_url(config, "海边"))
            client = TestClient(create_app(config))
            response = client.get("/search", params={"q": "summer beach", "limit": 8})
            self.assertEqual(response.status_code, 200)
            self.assertIn("summer-beach.jpg", response.text)


if __name__ == "__main__":
    unittest.main()
