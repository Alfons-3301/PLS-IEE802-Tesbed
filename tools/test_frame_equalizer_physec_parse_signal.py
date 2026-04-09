#!/usr/bin/env python3

from pathlib import Path


def assert_contains(text: str, needle: str, context: str) -> None:
    if needle not in text:
        raise AssertionError(f"missing '{needle}' in {context}")


def main() -> None:
    repo_root = Path(__file__).resolve().parents[1]
    source_path = repo_root / "lib" / "frame_equalizer_impl.cc"
    source = source_path.read_text()

    assert_contains(source, "#include <algorithm>", "frame_equalizer_impl.cc include list")
    assert_contains(source, '#include "physec_utils.h"', "frame_equalizer_impl.cc include list")
    assert_contains(source, "case 6:", "parse_signal switch")
    assert_contains(source, "const bool physec_flag = decoded_bits[4];", "parse_signal PHYSEC marker")
    assert_contains(source, "if (physec_flag && r != 6)", "parse_signal PHYSEC marker")
    assert_contains(source, "if (!physec_flag)", "parse_signal PHYSEC case")
    assert_contains(source, "d_frame_encoding = 8;", "parse_signal PHYSEC case")
    assert_contains(source, "auto layout = physec::compute_layout(d_frame_bytes);", "parse_signal PHYSEC case")
    assert_contains(source, "d_frame_mod = d_16qam;", "parse_signal PHYSEC case")
    assert_contains(source, 'dout << "Encoding: PHYSEC 16-QAM   ";', "parse_signal PHYSEC case")
    assert_contains(source, 'pmt::string_to_symbol("packet_len")', "signal metadata publication")

    print("test_frame_equalizer_physec_parse_signal: all checks passed")


if __name__ == "__main__":
    main()
