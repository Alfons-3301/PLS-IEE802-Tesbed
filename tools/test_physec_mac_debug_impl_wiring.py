#!/usr/bin/env python3

from pathlib import Path


def assert_contains(text: str, needle: str, context: str) -> None:
    if needle not in text:
        raise AssertionError(f"missing '{needle}' in {context}")


def main() -> None:
    repo_root = Path(__file__).resolve().parents[1]

    cmake_text = (repo_root / "include" / "ieee802_11" / "CMakeLists.txt").read_text()
    assert_contains(cmake_text, "physec_mac_debug.h", "include/ieee802_11/CMakeLists.txt")

    cmake_text = (repo_root / "lib" / "CMakeLists.txt").read_text()
    assert_contains(cmake_text, "physec_mac_debug_impl.cc", "lib/CMakeLists.txt")

    header_path = repo_root / "include" / "ieee802_11" / "physec_mac_debug.h"
    header_text = header_path.read_text()
    assert_contains(header_text, "class IEEE802_11_API physec_mac_debug", header_path.name)
    assert_contains(header_text, "virtual void reset_sequence_counter() = 0;", header_path.name)

    impl_path = repo_root / "lib" / "physec_mac_debug_impl.cc"
    impl_text = impl_path.read_text()
    assert_contains(impl_text, "class physec_mac_debug_impl : public physec_mac_debug", impl_path.name)
    assert_contains(impl_text, 'message_port_register_in(pmt::mp("ctrl in"));', impl_path.name)
    assert_contains(impl_text, "void ctrl_in(pmt::pmt_t msg)", impl_path.name)
    assert_contains(impl_text, "bool should_reset(pmt::pmt_t msg) const", impl_path.name)
    assert_contains(impl_text, "std::lock_guard<std::mutex> guard(d_mutex);", impl_path.name)
    assert_contains(impl_text, "void reset_sequence_counter() override", impl_path.name)
    assert_contains(impl_text, "physec_mac_debug::sptr physec_mac_debug::make", impl_path.name)

    print("test_physec_mac_debug_impl_wiring: all checks passed")


if __name__ == "__main__":
    main()
