#!/usr/bin/env python3

from __future__ import annotations

import hashlib
from pathlib import Path


EXPECTED = {
    "examples/debug_out_rx.txt": {
        "size": 117322,
        "sha256": "50ce20f9be58c97040cd48b243f4b0cae32ec07e7be22e6c296a4ca38ee1bfb4",
        "line1_prefix": "seq=0 frag=0 payload_bytes=15604 bits=124832 errs=8 BER=",
    },
    "examples/debug_out_tx.txt": {
        "size": 24237252,
        "sha256": "b6c012afc8e2a6096e0383542a2b05d365a6a92a717a5fac8f3a4b6626a5e613",
        "line1_prefix": "seq=0 frag=0 len=15918 meta=((crc_included . #t))",
    },
}


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def first_line(path: Path) -> str:
    with path.open("r", encoding="utf-8") as handle:
        return handle.readline().rstrip("\n")


def main() -> None:
    repo_root = Path(__file__).resolve().parents[1]
    for rel_path, expected in EXPECTED.items():
        path = repo_root / rel_path
        if not path.exists():
            raise AssertionError(f"missing artifact: {rel_path}")

        size = path.stat().st_size
        if size != expected["size"]:
            raise AssertionError(
                f"size mismatch for {rel_path}: got {size}, expected {expected['size']}"
            )

        digest = file_sha256(path)
        if digest != expected["sha256"]:
            raise AssertionError(
                f"sha256 mismatch for {rel_path}: got {digest}, expected {expected['sha256']}"
            )

        line1 = first_line(path)
        if not line1.startswith(expected["line1_prefix"]):
            raise AssertionError(
                f"unexpected first line in {rel_path}: {line1[:120]}"
            )

    print("test_debug_out_artifacts: all checks passed")


if __name__ == "__main__":
    main()
