"""Content-addressed blob store for all large page content (design spec §9).

Raw bytes keyed by SHA256 — content-type agnostic. Callers decide what to write
and how to pre-process it (images: ``oxipng.optimize_from_memory`` first; Page
JSON: ``page.to_dict()`` → UTF-8). Satisfies ``pdomain_book_tools.ocr.
BlobStoreProtocol`` (book-tools 0.17). Lifecycle consumers only.
"""

from __future__ import annotations

import os
import tempfile
from hashlib import sha256
from pathlib import Path


class BlobStore:
    """Per-project ``<project>/.pd-pages/blobs/<sha256>`` store."""

    def __init__(self, project_dir: Path) -> None:
        self._blobs_dir = Path(project_dir) / "blobs"
        self._blobs_dir.mkdir(parents=True, exist_ok=True)

    def write(self, data: bytes) -> str:
        """SHA256 the bytes, store if new (atomically), return the hash."""
        digest = sha256(data).hexdigest()
        path = self._blobs_dir / digest
        if not path.exists():
            tmp_path: Path | None = None
            try:
                with tempfile.NamedTemporaryFile(
                    dir=self._blobs_dir,
                    prefix=f".{digest}.",
                    suffix=".tmp",
                    delete=False,
                ) as tmp_file:
                    tmp_path = Path(tmp_file.name)
                    tmp_file.write(data)
                    tmp_file.flush()
                    os.fsync(tmp_file.fileno())
                tmp_path.replace(path)  # atomic on POSIX
                tmp_path = None
                self._fsync_blobs_dir()
            finally:
                if tmp_path is not None:
                    tmp_path.unlink(missing_ok=True)
        return digest

    def _fsync_blobs_dir(self) -> None:
        """Flush the blobs directory entry to disk on POSIX filesystems."""
        if not hasattr(os, "O_DIRECTORY"):
            return
        dir_fd = os.open(self._blobs_dir, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(dir_fd)
        finally:
            os.close(dir_fd)

    def read(self, hash: str) -> bytes:
        """Return raw bytes for a blob identified by its SHA256 hash."""
        return (self._blobs_dir / hash).read_bytes()

    def exists(self, hash: str) -> bool:
        """Return True if a blob with the given SHA256 hash exists in the store."""
        return (self._blobs_dir / hash).is_file()

    def prune_orphans(self, live_refs: set[str]) -> list[str]:
        """Delete blobs whose hash is not in ``live_refs``. Returns deleted hashes."""
        deleted: list[str] = []
        for path in sorted(self._blobs_dir.iterdir()):
            if path.is_file() and not path.name.endswith(".tmp") and path.name not in live_refs:
                path.unlink()
                deleted.append(path.name)
        return deleted
