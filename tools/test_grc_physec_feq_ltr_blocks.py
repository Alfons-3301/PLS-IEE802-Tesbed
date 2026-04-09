#!/usr/bin/env python3

from pathlib import Path


def assert_contains(text: str, needle: str, context: str) -> None:
    if needle not in text:
        raise AssertionError(f"missing '{needle}' in {context}")


def main() -> None:
    repo_root = Path(__file__).resolve().parents[1]
    grc_dir = repo_root / "grc"

    feq_path = grc_dir / "physec_frame_equalizer.block.yml"
    ltr_path = grc_dir / "physec_length_tag_rewriter.block.yml"

    feq_text = feq_path.read_text()
    assert_contains(feq_text, "id: physec_frame_equalizer", feq_path.name)
    assert_contains(feq_text, "label: PHYSEC Frame Equalizer", feq_path.name)
    assert_contains(
        feq_text,
        "make: ieee802_11.physec_frame_equalizer(${algo}, ${freq}, ${bw}, ${log}, ${debug}, ${filter_non_physec})",
        feq_path.name,
    )
    assert_contains(feq_text, "id: filter_non_physec", feq_path.name)
    assert_contains(feq_text, "id: symbols", feq_path.name)

    ltr_text = ltr_path.read_text()
    assert_contains(ltr_text, "id: physec_length_tag_rewriter", ltr_path.name)
    assert_contains(ltr_text, "label: PHYSEC Length Tag Rewriter", ltr_path.name)
    assert_contains(
        ltr_text,
        "make: ieee802_11.physec_length_tag_rewriter(${debug})",
        ltr_path.name,
    )
    assert_contains(ltr_text, "documentation: |", ltr_path.name)

    cmake_path = grc_dir / "CMakeLists.txt"
    cmake_text = cmake_path.read_text()
    assert_contains(cmake_text, "physec_frame_equalizer.block.yml", cmake_path.name)
    assert_contains(cmake_text, "physec_length_tag_rewriter.block.yml", cmake_path.name)

    print("test_grc_physec_feq_ltr_blocks: all checks passed")


if __name__ == "__main__":
    main()
