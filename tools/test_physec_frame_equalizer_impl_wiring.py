#!/usr/bin/env python3

from pathlib import Path


def assert_contains(text: str, needle: str, context: str) -> None:
    if needle not in text:
        raise AssertionError(f"missing '{needle}' in {context}")


def main() -> None:
    repo_root = Path(__file__).resolve().parents[1]

    cmake_text = (repo_root / "lib" / "CMakeLists.txt").read_text()
    assert_contains(cmake_text, "physec_frame_equalizer_impl.cc", "lib/CMakeLists.txt")

    header_path = repo_root / "lib" / "physec_frame_equalizer_impl.h"
    header_text = header_path.read_text()
    assert_contains(
        header_text,
        "class physec_frame_equalizer_impl : public physec_frame_equalizer",
        header_path.name,
    )
    assert_contains(header_text, "bool d_filter_non_physec;", header_path.name)
    assert_contains(header_text, "int d_last_frame_bytes;", header_path.name)
    assert_contains(header_text, "bool d_last_frame_valid;", header_path.name)
    assert_contains(header_text, "Encoding d_last_frame_encoding;", header_path.name)

    impl_path = repo_root / "lib" / "physec_frame_equalizer_impl.cc"
    impl_text = impl_path.read_text()
    assert_contains(
        impl_text,
        "physec_frame_equalizer::sptr physec_frame_equalizer::make(",
        impl_path.name,
    )
    assert_contains(impl_text, "uint8_t sig_bits[48];", impl_path.name)
    assert_contains(
        impl_text,
        "uint8_t* out_bits_ptr = (d_current_symbol == 2) ? sig_bits : (out + o * 48);",
        impl_path.name,
    )
    assert_contains(impl_text, "if (decode_signal_field(sig_bits))", impl_path.name)
    assert_contains(impl_text, "physec::compute_layout(d_frame_bytes)", impl_path.name)
    assert_contains(impl_text, "publish_physec_tags(o, beta);", impl_path.name)
    assert_contains(impl_text, "pmt::mp(\"packet_len\")", impl_path.name)
    assert_contains(
        impl_text,
        "const long packet_len = static_cast<long>(d_frame_symbols) * DATA_CARRIERS;",
        impl_path.name,
    )
    assert_contains(impl_text, "d_last_frame_bytes = 0;", impl_path.name)
    assert_contains(impl_text, "d_last_frame_valid = false;", impl_path.name)
    assert_contains(impl_text, "d_last_frame_encoding = Encoding::BPSK_1_2;", impl_path.name)
    assert_contains(impl_text, "constexpr bool DEBUG_FORCE_PHYSEC = true;", impl_path.name)
    assert_contains(impl_text, "if (DEBUG_FORCE_PHYSEC) { // <<< DEBUG block", impl_path.name)
    assert_contains(
        impl_text,
        "int forced_psdu_len = physec::clamp_psdu_length(physec::PHYSEC_DEBUG_PSDU_LEN);",
        impl_path.name,
    )
    assert_contains(
        impl_text,
        "return true; // Done: we skip normal SIGNAL parsing entirely.",
        impl_path.name,
    )
    assert_contains(impl_text, "SIGNAL parity failed -- attempting recovery", impl_path.name)
    assert_contains(impl_text, "auto dump_signal_bits = [&](const char* /*reason*/)", impl_path.name)
    assert_contains(impl_text, "const int sanitized_length = physec::clamp_psdu_length(original_length);", impl_path.name)
    assert_contains(impl_text, "if (sanitized_length <= 0)", impl_path.name)
    assert_contains(impl_text, "PHYSEC equalizer: truncated PSDU length", impl_path.name)
    assert_contains(impl_text, "d_frame_bytes = d_last_frame_bytes;", impl_path.name)
    assert_contains(impl_text, "d_last_frame_valid = true;", impl_path.name)
    assert_contains(impl_text, "d_last_frame_encoding = selected_encoding;", impl_path.name)

    print("test_physec_frame_equalizer_impl_wiring: all checks passed")


if __name__ == "__main__":
    main()
