#!/usr/bin/env python3

from pathlib import Path


def assert_contains(text: str, needle: str, context: str) -> None:
    if needle not in text:
        raise AssertionError(f"missing '{needle}' in {context}")


def main() -> None:
    repo_root = Path(__file__).resolve().parents[1]

    python_cmake = (repo_root / "python" / "CMakeLists.txt").read_text()
    assert_contains(python_cmake, "privacy_amplifier.py", "python/CMakeLists.txt")

    init_text = (repo_root / "python" / "__init__.py").read_text()
    assert_contains(
        init_text,
        "from .privacy_amplifier import PrivacyAmplificationPdu",
        "python/__init__.py",
    )
    assert_contains(
        init_text,
        'sys.modules.setdefault("gnuradio.ieee802_11", sys.modules[__name__])',
        "python/__init__.py",
    )

    impl_text = (repo_root / "python" / "privacy_amplifier.py").read_text()
    assert_contains(impl_text, "class PrivacyAmplificationPdu(gr.basic_block):", "privacy_amplifier.py")
    assert_contains(
        impl_text,
        "self._port_enc_in = pmt.intern(\"encoder in\")",
        "privacy_amplifier.py",
    )
    assert_contains(
        impl_text,
        "self._port_dec_out = pmt.intern(\"decoder out\")",
        "privacy_amplifier.py",
    )
    assert_contains(impl_text, "def _invert_bool_matrix(mat: np.ndarray)", "privacy_amplifier.py")
    assert_contains(impl_text, "def _encode_bits(self, message_bits: np.ndarray)", "privacy_amplifier.py")
    assert_contains(impl_text, "def _decode_bits(self, received_bits: np.ndarray)", "privacy_amplifier.py")

    grc_text = (repo_root / "grc" / "physec_privacy_amplifier.block.yml").read_text()
    assert_contains(grc_text, "id: physec_privacy_amplifier", "physec_privacy_amplifier.block.yml")
    assert_contains(grc_text, "category: '[IEEE802.11]'", "physec_privacy_amplifier.block.yml")
    assert_contains(grc_text, "ieee802_11.PrivacyAmplificationPdu(", "physec_privacy_amplifier.block.yml")
    assert_contains(grc_text, "id: encoder in", "physec_privacy_amplifier.block.yml")
    assert_contains(grc_text, "id: decoder out", "physec_privacy_amplifier.block.yml")

    print("test_privacy_amplifier_wiring: all checks passed")


if __name__ == "__main__":
    main()
