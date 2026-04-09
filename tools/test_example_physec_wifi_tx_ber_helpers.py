#!/usr/bin/env python3

from pathlib import Path
import hashlib


EXPECTED = {
    "examples/physec_wifi_tx_ber_calculator_epy.py": {
        "sha256": "f0c31426b51b456cf1093243681b16168cb935fbab44147c0153aaee1cd285df",
        "anchors": [
            "class ber_calculator(gr.basic_block):",
            "self.message_port_register_out(pmt.intern(\"out\"))",
            "def _handle_pdu(self, msg):",
        ],
    },
    "examples/physec_wifi_tx_ber_plotter_epy.py": {
        "sha256": "32d2cec18f0f370f9a2b3249161b9c1cf1ae889ad7dac9e9b96ae7ab1da39f42",
        "anchors": [
            "class ber_qt_plot(gr.basic_block):",
            "class _BERWindow(QtWidgets.QWidget):",
            "self.message_port_register_in(pmt.intern(\"in\"))",
        ],
    },
}


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def assert_contains(text: str, needle: str, context: str) -> None:
    if needle not in text:
        raise AssertionError(f"missing '{needle}' in {context}")


def main() -> None:
    repo_root = Path(__file__).resolve().parents[1]
    for rel_path, spec in EXPECTED.items():
        path = repo_root / rel_path
        if not path.exists():
            raise AssertionError(f"missing BER helper module: {rel_path}")

        text = path.read_text()
        for anchor in spec["anchors"]:
            assert_contains(text, anchor, rel_path)

        digest = file_sha256(path)
        if digest != spec["sha256"]:
            raise AssertionError(
                f"sha256 mismatch for {rel_path}: got {digest}, expected {spec['sha256']}"
            )

    print("test_example_physec_wifi_tx_ber_helpers: all checks passed")


if __name__ == "__main__":
    main()
