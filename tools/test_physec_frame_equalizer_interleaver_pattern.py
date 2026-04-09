#!/usr/bin/env python3

import re
from pathlib import Path


def main() -> None:
    repo_root = Path(__file__).resolve().parents[1]
    source_path = repo_root / "lib" / "physec_frame_equalizer_impl.cc"
    source = source_path.read_text()

    pattern_re = re.compile(
        r"interleaver_pattern\[48\]\s*=\s*\{(?P<body>[^}]*)\};",
        re.MULTILINE | re.DOTALL,
    )
    match = pattern_re.search(source)
    if not match:
        raise AssertionError("could not locate interleaver_pattern[48] definition")

    values = [int(token) for token in re.findall(r"-?\d+", match.group("body"))]
    if len(values) != 48:
        raise AssertionError(f"expected 48 pattern values, found {len(values)}")

    expected = list(range(48))
    if sorted(values) != expected:
        raise AssertionError(
            "interleaver pattern must be a permutation of 0..47; found "
            f"min={min(values)} max={max(values)}"
        )

    print("test_physec_frame_equalizer_interleaver_pattern: all checks passed")


if __name__ == "__main__":
    main()
