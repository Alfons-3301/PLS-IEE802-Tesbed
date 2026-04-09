#!/usr/bin/env python3

from pathlib import Path


def assert_contains(text: str, needle: str, context: str) -> None:
    if needle not in text:
        raise AssertionError(f"missing '{needle}' in {context}")


def main() -> None:
    repo_root = Path(__file__).resolve().parents[1]
    header_path = repo_root / "lib" / "utils.h"
    header_text = header_path.read_text()

    assert_contains(
        header_text,
        "#define IEEE802_11_MAX_PSDU_SIZE 16200",
        header_path.name,
    )
    assert_contains(
        header_text,
        "#define MAX_PAYLOAD_SIZE IEEE802_11_MAX_PAYLOAD_SIZE",
        header_path.name,
    )
    assert_contains(
        header_text,
        "inline constexpr int PHYSEC_DEBUG_PSDU_LEN = MAX_PSDU_SIZE;",
        header_path.name,
    )
    assert_contains(header_text, "inline int clamp_psdu_length(int64_t requested_length)", header_path.name)
    assert_contains(header_text, "if (requested_length > MAX_PSDU_SIZE)", header_path.name)
    assert_contains(header_text, "return MAX_PSDU_SIZE;", header_path.name)

    print("test_utils_physec_limits: all checks passed")


if __name__ == "__main__":
    main()
