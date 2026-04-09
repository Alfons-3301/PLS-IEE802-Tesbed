#!/usr/bin/env python3

from pathlib import Path


def assert_contains(text: str, needle: str, context: str) -> None:
    if needle not in text:
        raise AssertionError(f"missing '{needle}' in {context}")


def main() -> None:
    repo_root = Path(__file__).resolve().parents[1]
    source_path = repo_root / "lib" / "signal_field_impl.cc"
    source = source_path.read_text()

    assert_contains(source, '#include "physec_utils.h"', source_path.name)
    assert_contains(
        source,
        "const bool is_physec = (ofdm.encoding == PHYSEC_QAM16_1_32);",
        source_path.name,
    )
    assert_contains(source, "signal_header[4] = is_physec ? 1 : 0;", source_path.name)
    assert_contains(source, "if (ofdm.encoding == PHYSEC_QAM16_1_32)", source_path.name)
    assert_contains(source, "const auto layout = gr::ieee802_11::physec::compute_layout(len);", source_path.name)
    assert_contains(source, "frame.n_sym = layout.n_sym;", source_path.name)
    assert_contains(source, "frame.n_data_bits = layout.total_original_bits;", source_path.name)

    print("test_signal_field_physec_marker: all checks passed")


if __name__ == "__main__":
    main()
