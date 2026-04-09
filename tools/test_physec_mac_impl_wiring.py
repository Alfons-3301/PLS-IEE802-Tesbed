#!/usr/bin/env python3

from pathlib import Path


def assert_contains(text: str, needle: str, context: str) -> None:
    if needle not in text:
        raise AssertionError(f"missing '{needle}' in {context}")


def main() -> None:
    repo_root = Path(__file__).resolve().parents[1]

    cmake_text = (repo_root / "lib" / "CMakeLists.txt").read_text()
    assert_contains(cmake_text, "physec_mac_impl.cc", "lib/CMakeLists.txt")

    impl_path = repo_root / "lib" / "physec_mac_impl.cc"
    impl_text = impl_path.read_text()
    assert_contains(impl_text, "class physec_mac_impl : public physec_mac", impl_path.name)
    assert_contains(impl_text, 'message_port_register_out(pmt::mp("phy out"));', impl_path.name)
    assert_contains(impl_text, 'message_port_register_out(pmt::mp("app out"));', impl_path.name)
    assert_contains(impl_text, "void app_in(pmt::pmt_t msg)", impl_path.name)
    assert_contains(impl_text, "void phy_in(pmt::pmt_t msg)", impl_path.name)
    assert_contains(impl_text, "boost::crc_32_type result;", impl_path.name)
    assert_contains(impl_text, "const uint32_t header_crc = result.checksum();", impl_path.name)
    assert_contains(impl_text, "std::memcpy(d_psdu + HEADER_BYTES, &header_crc, CRC_BYTES);", impl_path.name)
    assert_contains(
        impl_text,
        "std::memcpy(d_psdu + HEADER_BYTES + CRC_BYTES, msdu, msdu_size);",
        impl_path.name,
    )
    assert_contains(impl_text, "physec_mac::sptr physec_mac::make", impl_path.name)

    print("test_physec_mac_impl_wiring: all checks passed")


if __name__ == "__main__":
    main()
