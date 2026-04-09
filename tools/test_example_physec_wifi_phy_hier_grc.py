#!/usr/bin/env python3

from pathlib import Path


def assert_contains(text: str, needle: str, context: str) -> None:
    if needle not in text:
        raise AssertionError(f"missing '{needle}' in {context}")


def main() -> None:
    repo_root = Path(__file__).resolve().parents[1]
    path = repo_root / "examples" / "physec_wifi_phy_hier.grc"
    text = path.read_text()

    assert_contains(text, "id: physec_wifi_phy_hier", path.name)
    assert_contains(text, "ieee802_11.Encoding.PHYSEC_QAM16_1_32", path.name)
    assert_contains(text, "id: physec_ieee802_11_mapper", path.name)
    assert_contains(text, "id: physec_ieee802_11_decode_mac", path.name)
    assert_contains(text, "[pad_source_1, out, physec_ieee802_11_mapper_0, in]", path.name)
    assert_contains(text, "[ieee802_11_frame_equalizer_0, '0', physec_ieee802_11_decode_mac_0, '0']", path.name)

    print("test_example_physec_wifi_phy_hier_grc: all checks passed")


if __name__ == "__main__":
    main()
