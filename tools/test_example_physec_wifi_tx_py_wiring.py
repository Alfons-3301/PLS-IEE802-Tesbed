#!/usr/bin/env python3

from pathlib import Path
import hashlib


EXPECTED_SHA256 = "b7cce23f0bee271673cda399920d12826dc7f1610e3211a8f646d42bf60f2f97"


def assert_contains(text: str, needle: str, context: str) -> None:
    if needle not in text:
        raise AssertionError(f"missing '{needle}' in {context}")


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> None:
    repo_root = Path(__file__).resolve().parents[1]
    path = repo_root / "examples" / "physec_wifi_tx.py"
    text = path.read_text()

    assert_contains(text, "class physec_wifi_tx(gr.top_block, Qt.QWidget):", path.name)
    assert_contains(
        text,
        "import physec_wifi_tx_pdu_chunker_epy as pdu_chunker_epy",
        path.name,
    )
    assert_contains(
        text,
        "import physec_wifi_tx_file_reconstructor_block_epy_0 as file_reconstructor_block_epy_0",
        path.name,
    )
    assert_contains(
        text,
        "import physec_wifi_tx_image_viewer_epy_0 as image_viewer_epy_0",
        path.name,
    )
    assert_contains(
        text,
        "self.physec_ieee802_11_mac_debug_0 = ieee802_11.physec_mac_debug",
        path.name,
    )
    assert_contains(
        text,
        "self.msg_connect((self.pdu_chunker_epy, 'out'), (self.physec_ieee802_11_mac_debug_0, 'app in'))",
        path.name,
    )

    digest = file_sha256(path)
    if digest != EXPECTED_SHA256:
        raise AssertionError(
            f"sha256 mismatch for {path.name}: got {digest}, expected {EXPECTED_SHA256}"
        )

    print("test_example_physec_wifi_tx_py_wiring: all checks passed")


if __name__ == "__main__":
    main()
