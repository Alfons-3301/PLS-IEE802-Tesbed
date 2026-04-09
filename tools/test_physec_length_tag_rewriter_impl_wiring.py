#!/usr/bin/env python3

from pathlib import Path


def assert_contains(text: str, needle: str, context: str) -> None:
    if needle not in text:
        raise AssertionError(f"missing '{needle}' in {context}")


def main() -> None:
    repo_root = Path(__file__).resolve().parents[1]

    cmake_text = (repo_root / "lib" / "CMakeLists.txt").read_text()
    assert_contains(cmake_text, "physec_length_tag_rewriter_impl.cc", "lib/CMakeLists.txt")

    header_path = repo_root / "lib" / "physec_length_tag_rewriter_impl.h"
    header_text = header_path.read_text()
    assert_contains(
        header_text,
        "class physec_length_tag_rewriter_impl : public physec_length_tag_rewriter",
        header_path.name,
    )
    assert_contains(header_text, "static constexpr int DATA_CARRIERS = 48;", header_path.name)

    impl_path = repo_root / "lib" / "physec_length_tag_rewriter_impl.cc"
    impl_text = impl_path.read_text()
    assert_contains(
        impl_text,
        "physec_length_tag_rewriter::sptr physec_length_tag_rewriter::make(bool debug)",
        impl_path.name,
    )
    assert_contains(impl_text, "if (!(info.have_psdu && info.have_encoding)) {", impl_path.name)
    assert_contains(impl_text, "dropping header packet_len=", impl_path.name)
    assert_contains(impl_text, "info.psdu_len = physec::clamp_psdu_length(raw_len);", impl_path.name)
    assert_contains(impl_text, "sanitized_tag.value = pmt::from_long(info.psdu_len);", impl_path.name)
    assert_contains(impl_text, "truncating psdu_len tag", impl_path.name)
    assert_contains(impl_text, "const int sanitized_psdu = physec::clamp_psdu_length(info.psdu_len);", impl_path.name)
    assert_contains(impl_text, "skipping frame with invalid psdu_len=", impl_path.name)
    assert_contains(impl_text, "physec::compute_layout(sanitized_psdu)", impl_path.name)
    assert_contains(impl_text, "info.encoding == gr::ieee802_11::PHYSEC_QAM16_1_32", impl_path.name)
    assert_contains(impl_text, "} else if (!info.have_packet) {", impl_path.name)
    assert_contains(impl_text, "d_key_packet_len", impl_path.name)
    assert_contains(impl_text, "set_tag_propagation_policy(TPP_DONT);", impl_path.name)

    print("test_physec_length_tag_rewriter_impl_wiring: all checks passed")


if __name__ == "__main__":
    main()
