#!/usr/bin/env python3

from pathlib import Path


def assert_contains(text: str, needle: str, context: str) -> None:
    if needle not in text:
        raise AssertionError(f"missing '{needle}' in {context}")


def main() -> None:
    repo_root = Path(__file__).resolve().parents[1]
    path = repo_root / "examples" / "physec_wifi_tx.grc"
    text = path.read_text()

    assert_contains(text, "id: physec_wifi_tx", path.name)
    assert_contains(text, "id: physec_ieee802_11_mac", path.name)
    assert_contains(text, "encoding: ieee802_11.Encoding.PHYSEC_QAM16_1_32", path.name)
    assert_contains(text, "[blocks_message_strobe_0_0, strobe, physec_ieee802_11_mac_0, app in]", path.name)
    assert_contains(text, "[physec_ieee802_11_mac_0, phy out, physec_wifi_phy_hier_0, mac_in]", path.name)
    assert_contains(text, "[network_socket_pdu_0, pdus, physec_ieee802_11_mac_0, app in]", path.name)

    print("test_example_physec_wifi_tx_grc: all checks passed")


if __name__ == "__main__":
    main()
