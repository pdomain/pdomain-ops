from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
from typing import TYPE_CHECKING

import pytest

from pdomain_ops.blob_store import BlobStore

if TYPE_CHECKING:
    from pdomain_book_tools.ocr import BlobStoreProtocol


def test_write_returns_sha256_and_dedupes(tmp_path: Path) -> None:
    store = BlobStore(tmp_path)
    data = b"the quick brown fox"
    h = store.write(data)
    assert h == sha256(data).hexdigest()
    assert store.write(data) == h  # idempotent re-write
    blobs = list((tmp_path / "blobs").iterdir())
    assert len(blobs) == 1


def test_read_round_trips(tmp_path: Path) -> None:
    store = BlobStore(tmp_path)
    h = store.write(b"payload bytes")
    assert store.read(h) == b"payload bytes"


def test_exists(tmp_path: Path) -> None:
    store = BlobStore(tmp_path)
    h = store.write(b"x")
    assert store.exists(h) is True
    assert store.exists("0" * 64) is False


def test_prune_orphans_deletes_unreferenced(tmp_path: Path) -> None:
    store = BlobStore(tmp_path)
    keep = store.write(b"keep me")
    drop = store.write(b"drop me")
    deleted = store.prune_orphans(live_refs={keep})
    assert deleted == [drop]
    assert store.exists(keep) is True
    assert store.exists(drop) is False


def test_blobstore_satisfies_protocol(tmp_path: Path) -> None:
    # Structural conformance to the Plan-1 BlobStoreProtocol: this annotated
    # assignment makes basedpyright fail `just typecheck` if BlobStore ever
    # drifts from `read(self, hash: str) -> bytes`. Runtime asserts are secondary.
    store: BlobStoreProtocol = BlobStore(tmp_path)
    concrete = BlobStore(tmp_path)
    h = concrete.write(b"hi")
    assert store.read(h) == b"hi"


def test_write_concurrent_identical_and_distinct_bytes_is_race_free(tmp_path: Path) -> None:
    store = BlobStore(tmp_path)
    payloads = [f"blob-payload-{idx}-".encode() * 64 for idx in range(40)]
    expected_hashes = {sha256(data).hexdigest(): data for data in payloads}
    errors: list[BaseException] = []

    def writer(data: bytes) -> str | None:
        try:
            return store.write(data)
        except Exception as exc:
            errors.append(exc)
            return None

    with ThreadPoolExecutor(max_workers=8) as pool:
        futures = [pool.submit(writer, data) for data in payloads for _ in range(8)]
        results = [res for fut in futures if (res := fut.result()) is not None]

    assert errors == []
    assert len(results) == 320
    for digest, data in expected_hashes.items():
        assert store.read(digest) == data
    leftover_tmp = [p for p in (tmp_path / "blobs").iterdir() if p.name.endswith(".tmp")]
    assert leftover_tmp == []


def test_write_cleans_up_temp_file_on_replace_failure(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    store = BlobStore(tmp_path)

    def fail_replace(self: Path, target: Path) -> Path:
        raise OSError("simulated replace failure")

    monkeypatch.setattr(Path, "replace", fail_replace)
    with pytest.raises(OSError, match="simulated replace failure"):
        store.write(b"should-clean-up")

    leftover = list((tmp_path / "blobs").iterdir())
    assert leftover == []
