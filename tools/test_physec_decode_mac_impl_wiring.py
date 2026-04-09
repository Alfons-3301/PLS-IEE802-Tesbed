#!/usr/bin/env python3

from pathlib import Path


def assert_contains(text: str, needle: str, context: str) -> None:
    if needle not in text:
        raise AssertionError(f"missing '{needle}' in {context}")


def main() -> None:
    repo_root = Path(__file__).resolve().parents[1]

    cmake_text = (repo_root / "lib" / "CMakeLists.txt").read_text()
    assert_contains(cmake_text, "physec_decode_mac_impl.cc", "lib/CMakeLists.txt")

    impl_path = repo_root / "lib" / "physec_decode_mac_impl.cc"
    impl_text = impl_path.read_text()
    assert_contains(impl_text, "class physec_decode_mac_impl : public physec_decode_mac", impl_path.name)
    assert_contains(impl_text, "bool supported_encoding(Encoding e)", impl_path.name)
    assert_contains(impl_text, "return e == PHYSEC_QAM16_1_32;", impl_path.name)
    assert_contains(impl_text, "constexpr int DATA_CARRIERS  = 48;", impl_path.name)
    assert_contains(impl_text, "const int len_data_raw = static_cast<int>(pmt::to_uint64(", impl_path.name)
    assert_contains(impl_text, "int len_data = physec::clamp_psdu_length(len_data_raw);", impl_path.name)
    assert_contains(impl_text, "PHYSEC decoder: truncated PSDU length", impl_path.name)
    assert_contains(impl_text, "if (d_drop_remaining > 0)", impl_path.name)
    assert_contains(impl_text, "schedule_drop(new_meta, \"empty metadata\");", impl_path.name)
    assert_contains(
        impl_text,
        "malformed frame (packet_len carriers exceed L-SIG capacity) -- dropping",
        impl_path.name,
    )
    assert_contains(impl_text, "bool activate_frame(", impl_path.name)
    assert_contains(impl_text, "int symbols_from_packet_len_unclamped(", impl_path.name)
    assert_contains(impl_text, "int derive_drop_symbols(", impl_path.name)
    assert_contains(impl_text, "schedule_drop(const pmt::pmt_t& meta, const char* /*reason*/)", impl_path.name)
    assert_contains(impl_text, "int  d_drop_remaining;", impl_path.name)
    assert_contains(impl_text, "bool d_drop_bad_crc;", impl_path.name)
    assert_contains(impl_text, "physec::compute_layout(len_data)", impl_path.name)
    assert_contains(impl_text, "physec::conv_decode(", impl_path.name)
    assert_contains(impl_text, "d_layout.encoded_protected_bits", impl_path.name)
    assert_contains(impl_text, "constexpr int HEADER_BYTES   = 24;", impl_path.name)
    assert_contains(impl_text, "constexpr int CRC_BYTES      = 4;", impl_path.name)
    assert_contains(
        impl_text,
        "std::memcpy(&received_header_crc, mac + HEADER_BYTES, CRC_BYTES);",
        impl_path.name,
    )
    assert_contains(impl_text, "const int header_bytes = std::min(psdu_size - CRC_BYTES, HEADER_BYTES);", impl_path.name)
    assert_contains(impl_text, "result.process_bytes(mac, header_bytes);", impl_path.name)
    assert_contains(
        impl_text,
        "std::vector<uint8_t> mpdu(static_cast<size_t>(psdu_size - CRC_BYTES));",
        impl_path.name,
    )
    assert_contains(
        impl_text,
        "mac + HEADER_BYTES + CRC_BYTES,",
        impl_path.name,
    )
    assert_contains(
        impl_text,
        'pmt::dict_add(d_meta, pmt::mp("physec_crc_header_only"), pmt::PMT_F);',
        impl_path.name,
    )
    assert_contains(
        impl_text,
        'pmt::dict_add(d_meta, pmt::mp("physec_crc_header_only"), pmt::PMT_T);',
        impl_path.name,
    )
    assert_contains(
        impl_text,
        "(d_drop_bad_crc ? \" -- dropping frame\" : \" -- forwarding anyway\")",
        impl_path.name,
    )
    assert_contains(impl_text, "if (d_drop_bad_crc) {", impl_path.name)
    assert_contains(
        impl_text,
        "physec_decode_mac::sptr physec_decode_mac::make(bool log, bool debug, bool drop_bad_crc)",
        impl_path.name,
    )

    print("test_physec_decode_mac_impl_wiring: all checks passed")


if __name__ == "__main__":
    main()
