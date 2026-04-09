#!/usr/bin/env python3

from pathlib import Path
import hashlib


EXPECTED = {
    "examples/physec_wifi_tx_pdu_chunker_epy.py": {
        "sha256": "0693fde92bdf2b4831ed82daf58521085bc380e0ce29c9665c3b8cd6c479a01d",
        "anchors": [
            "class LargePduChunker(gr.basic_block):",
            "self._port_mac = pmt.intern(\"mac ctrl\")",
            "def _reset_seq(self):",
        ],
    },
    "examples/physec_wifi_tx_file_reconstructor_block_epy_0.py": {
        "sha256": "ece099f8df189566d7a810e5e8e9ed9c665aacbbb907e2c0188d597fc8c6f41a",
        "anchors": [
            "class RxBlk(gr.basic_block):",
            "def _seq_from_mac(self, mac: bytes):",
            "def _reconstruct_from_frames(self, frames: list[bytes]) -> bytes:",
        ],
    },
    "examples/physec_wifi_tx_image_viewer_epy_0.py": {
        "sha256": "01b3682173da30c6d4af2a7ee2dabb15a563d69e56419ceb3025eb589567a572",
        "anchors": [
            "class RawRgb255ViewerGtk(gr.basic_block):",
            "gi.require_version('Gtk', '3.0')",
            "def _render_frame(self, rgb_np):",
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
            raise AssertionError(f"missing helper module: {rel_path}")

        text = path.read_text()
        for anchor in spec["anchors"]:
            assert_contains(text, anchor, rel_path)

        digest = file_sha256(path)
        if digest != spec["sha256"]:
            raise AssertionError(
                f"sha256 mismatch for {rel_path}: got {digest}, expected {spec['sha256']}"
            )

    print("test_example_physec_wifi_tx_helpers: all checks passed")


if __name__ == "__main__":
    main()
