#!/usr/bin/env python3

from pathlib import Path


EXPECTED_GLOBECOM_FILES = [
    "examples/globecom_demo_alpha.grc",
    "examples/globecom_demo_alpha.py",
    "examples/globecom_demo_alpha_file_reconstructor_block_epy_0.py",
    "examples/globecom_demo_alpha_general_pdu_chunker_epy.py",
    "examples/globecom_demo_alpha_general_pdu_chunker_epy_0.py",
    "examples/globecom_demo_alpha_general_pdu_chunker_wpad_epy_0.py",
    "examples/globecom_demo_alpha_general_pdu_collector_epy.py",
    "examples/globecom_demo_alpha_general_pdu_collector_epy_0.py",
    "examples/globecom_demo_alpha_general_pdu_collector_epy_1.py",
    "examples/globecom_demo_alpha_general_pdu_collector_epy_2.py",
    "examples/globecom_demo_alpha_general_pdu_collector_epy_2_0.py",
    "examples/globecom_demo_alpha_general_pdu_collector_epy_2_1.py",
    "examples/globecom_demo_alpha_hamming_codec_numpy_epy.py",
    "examples/globecom_demo_alpha_image_capture_block_epy_0.py",
    "examples/globecom_demo_alpha_image_transmitter_block_epy.py",
    "examples/globecom_demo_alpha_image_viewer_epy_0.py",
    "examples/globecom_demo_alpha_pdu_chunker_epy.py",
    "examples/globecom_demo_alpha_pdu_deinterleaver_epy_0.py",
    "examples/globecom_demo_alpha_pdu_deinterleaver_epy_0_0.py",
    "examples/globecom_demo_alpha_pdu_deinterleaver_epy_0_1.py",
    "examples/globecom_demo_alpha_pdu_interleaver_epy.py",
    "examples/globecom_demo_alpha_pdu_interleaver_epy_0.py",
    "examples/globecom_demo_alpha_pdu_to_file_finalize_epy.py",
    "examples/globecom_demo_alpha_polar_codec_numpy_epy.py",
    "examples/globecom_demo_alpha_uhf_epy_block_1.py",
]


def assert_contains(text: str, needle: str, context: str) -> None:
    if needle not in text:
        raise AssertionError(f"missing '{needle}' in {context}")


def main() -> None:
    repo_root = Path(__file__).resolve().parents[1]

    missing = [p for p in EXPECTED_GLOBECOM_FILES if not (repo_root / p).exists()]
    if missing:
        raise AssertionError("missing expected modular files:\n" + "\n".join(missing))

    if not (repo_root / "grc" / "polar_codec.grc").exists():
        raise AssertionError("missing grc/polar_codec.grc")
    if not (repo_root / "examples" / "fox.png").exists():
        raise AssertionError("missing examples/fox.png")

    main_py = (repo_root / "examples" / "globecom_demo_alpha.py").read_text()
    assert_contains(main_py, "from polar_codec import polar_codec", "globecom_demo_alpha.py")
    assert_contains(
        main_py,
        "import globecom_demo_alpha_pdu_interleaver_epy as pdu_interleaver_epy",
        "globecom_demo_alpha.py",
    )
    assert_contains(
        main_py,
        "import globecom_demo_alpha_uhf_epy_block_1 as uhf_epy_block_1",
        "globecom_demo_alpha.py",
    )

    print("test_example_globecom_demo_alpha_modular: all checks passed")


if __name__ == "__main__":
    main()
