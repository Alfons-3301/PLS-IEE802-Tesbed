#!/usr/bin/env python3

from pathlib import Path


def assert_contains(text: str, needle: str, context: str) -> None:
    if needle not in text:
        raise AssertionError(f"missing '{needle}' in {context}")


def main() -> None:
    repo_root = Path(__file__).resolve().parents[1]
    path = repo_root / "debug.py"
    text = path.read_text()

    assert_contains(text, "def read_bits(path):", path.name)
    assert_contains(text, "glob.glob('/tmp/physec_mapper_protected_*.bin')", path.name)
    assert_contains(text, "glob.glob('/tmp/physec_mapper_encoded_*.bin')", path.name)
    assert_contains(text, "physec_decoder_decoded_", path.name)
    assert_contains(text, "physec_decoder_encoded_", path.name)
    assert_contains(text, "print(sorted(glob.glob('/tmp/physec_mapper_protected_*.bin')))", path.name)

    print("test_debug_script_wiring: all checks passed")


if __name__ == "__main__":
    main()
