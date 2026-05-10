from __future__ import annotations

import csv
import hashlib
import re
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class ImageRecord:
    id: str
    filename: str
    abs_path: Path
    rel_path: str
    name: str
    tags: str
    source_text: str
    mtime: float
    size: int
    metadata: dict[str, str]


def scan_current_dir(cwd: Path, extensions: tuple[str, ...], labels_path: Path | None = None) -> list[ImageRecord]:
    root = cwd.resolve()
    labels = load_labels(labels_path)
    records: list[ImageRecord] = []
    if not root.exists():
        return records
    allowed = {item.lower() for item in extensions}
    for path in sorted(root.iterdir(), key=lambda item: item.name.lower()):
        if not path.is_file() or path.suffix.lower() not in allowed:
            continue
        resolved = path.resolve()
        rel_path = resolved.relative_to(root).as_posix()
        label_name, tags = labels.get(rel_path, ("", ""))
        name = label_name or humanize_stem(path.stem)
        stat = resolved.stat()
        source_text = " ".join(part for part in (name, tags, path.stem) if part).strip()
        metadata = {"tags": tags, "source_text": source_text}
        records.append(
            ImageRecord(
                id=stable_id(root, rel_path),
                filename=path.name,
                abs_path=resolved,
                rel_path=rel_path,
                name=name,
                tags=tags,
                source_text=source_text,
                mtime=stat.st_mtime,
                size=stat.st_size,
                metadata=metadata,
            )
        )
    return records


def load_labels(labels_path: Path | None) -> dict[str, tuple[str, str]]:
    if labels_path is None or not labels_path.exists():
        return {}
    labels: dict[str, tuple[str, str]] = {}
    with labels_path.open("r", encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)
        required = {"path", "name"}
        if not required.issubset(reader.fieldnames or set()):
            raise ValueError("labels CSV must include at least 'path' and 'name' columns")
        for row in reader:
            rel_path = (row.get("path") or "").strip()
            if not rel_path or "/" in rel_path.strip("/"):
                continue
            labels[rel_path] = ((row.get("name") or "").strip(), (row.get("tags") or "").strip())
    return labels


def stable_id(root: Path, rel_path: str) -> str:
    digest = hashlib.sha1(f"{root}:{rel_path}".encode("utf-8")).hexdigest()
    return digest[:24]


def humanize_stem(stem: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[_\-.]+", " ", stem)).strip() or stem
