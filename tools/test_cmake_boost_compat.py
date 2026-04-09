#!/usr/bin/env python3

from pathlib import Path


def assert_contains(text: str, needle: str, context: str) -> None:
    if needle not in text:
        raise AssertionError(f"missing '{needle}' in {context}")


def main() -> None:
    repo_root = Path(__file__).resolve().parents[1]
    path = repo_root / "CMakeLists.txt"
    text = path.read_text()

    assert_contains(text, "cmake_minimum_required(VERSION 3.8...4.2)", path.name)
    assert_contains(text, "if(POLICY CMP0167)", path.name)
    assert_contains(text, "cmake_policy(SET CMP0167 OLD)", path.name)
    assert_contains(text, "set(Boost_NO_BOOST_CMAKE ON)", path.name)

    boost_idx = text.find("set(Boost_NO_BOOST_CMAKE ON)")
    gnuradio_idx = text.find('find_package(Gnuradio "3.9" REQUIRED COMPONENTS filter fft digital analog blocks)')
    if boost_idx < 0 or gnuradio_idx < 0 or boost_idx > gnuradio_idx:
        raise AssertionError("Boost module fallback must be configured before find_package(Gnuradio ...)")

    print("test_cmake_boost_compat: all checks passed")


if __name__ == "__main__":
    main()
