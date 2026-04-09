#!/usr/bin/env python3

from pathlib import Path


def assert_contains(text: str, needle: str, context: str) -> None:
    if needle not in text:
        raise AssertionError(f"missing '{needle}' in {context}")


def main() -> None:
    repo_root = Path(__file__).resolve().parents[1]
    grc_dir = repo_root / "grc"

    expected_blocks = {
        "physec_ieee802_11_decode_mac.block.yml": {
            "id": "id: physec_ieee802_11_decode_mac",
            "make": "make: ieee802_11.physec_decode_mac(${log}, ${debug})",
            "category": "category: '[IEEE802.11_PHYSEC]'",
            "extra": "vlen: 48",
        },
        "physec_ieee802_11_mac.block.yml": {
            "id": "id: physec_ieee802_11_mac",
            "make": "make: ieee802_11.physec_mac(${src_mac}, ${dst_mac}, ${bss_mac})",
            "category": "category: '[IEEE802.11_PHYSEC]'",
            "extra": "${ len(src_mac) == 6 }",
        },
        "physec_ieee802_11_mac_debug.block.yml": {
            "id": "id: physec_ieee802_11_mac_debug",
            "make": "make: ieee802_11.physec_mac_debug(${src_mac}, ${dst_mac}, ${bss_mac})",
            "category": "category: '[IEEE802.11_PHYSEC]'",
            "extra": "id: ctrl in",
        },
        "physec_ieee802_11_mapper.block.yml": {
            "id": "id: physec_ieee802_11_mapper",
            "make": "make: ieee802_11.physec_mapper(${debug})",
            "category": "category: '[IEEE802.11_PHYSEC]'",
            "extra": "id: in",
        },
    }

    cmake_text = (grc_dir / "CMakeLists.txt").read_text()

    for filename, checks in expected_blocks.items():
        path = grc_dir / filename
        text = path.read_text()
        assert_contains(text, checks["id"], filename)
        assert_contains(text, checks["make"], filename)
        assert_contains(text, checks["category"], filename)
        assert_contains(text, checks["extra"], filename)
        assert_contains(cmake_text, filename, "grc/CMakeLists.txt")

    print("test_grc_physec_blocks: all checks passed")


if __name__ == "__main__":
    main()
