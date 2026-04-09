#!/usr/bin/env python3

from pathlib import Path


def assert_contains(text: str, needle: str, context: str) -> None:
    if needle not in text:
        raise AssertionError(f"missing '{needle}' in {context}")


def main() -> None:
    repo_root = Path(__file__).resolve().parents[1]

    cmake_text = (repo_root / "lib" / "CMakeLists.txt").read_text()
    assert_contains(cmake_text, "physec_mapper_impl.cc", "lib/CMakeLists.txt")

    impl_path = repo_root / "lib" / "physec_mapper_impl.cc"
    impl_text = impl_path.read_text()
    assert_contains(impl_text, "class physec_mapper_impl : public physec_mapper", impl_path.name)
    assert_contains(impl_text, "physec::compute_layout(psdu_length)", impl_path.name)
    assert_contains(impl_text, "physec::conv_encode(", impl_path.name)
    assert_contains(impl_text, "layout.protected_data_bits", impl_path.name)
    assert_contains(impl_text, "pmt::mp(\"encoding\")", impl_path.name)
    assert_contains(impl_text, "pmt::from_long(PHYSEC_QAM16_1_32)", impl_path.name)
    assert_contains(impl_text, "physec_mapper::sptr physec_mapper::make(bool debug)", impl_path.name)

    print("test_physec_mapper_impl_wiring: all checks passed")


if __name__ == "__main__":
    main()
