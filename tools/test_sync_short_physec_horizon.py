#!/usr/bin/env python3

from pathlib import Path


def assert_contains(text: str, needle: str, context: str) -> None:
    if needle not in text:
        raise AssertionError(f"missing '{needle}' in {context}")


def main() -> None:
    repo_root = Path(__file__).resolve().parents[1]
    path = repo_root / "lib" / "sync_short.cc"
    text = path.read_text()

    assert_contains(
        text,
        "static const int MAX_SAMPLES = 540 * 80 * 10;",
        path.name,
    )

    print("test_sync_short_physec_horizon: all checks passed")


if __name__ == "__main__":
    main()
