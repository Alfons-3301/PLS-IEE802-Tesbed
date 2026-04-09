#!/usr/bin/env python3

from pathlib import Path


def assert_contains(text: str, needle: str, context: str) -> None:
    if needle not in text:
        raise AssertionError(f"missing '{needle}' in {context}")


def main() -> None:
    repo_root = Path(__file__).resolve().parents[1]
    cmake_lists = repo_root / "CMakeLists.txt"
    cmake_text = cmake_lists.read_text()

    interp_path = repo_root / "cmake" / "Modules" / "FindPythonInterp.cmake"
    libs_path = repo_root / "cmake" / "Modules" / "FindPythonLibs.cmake"

    interp_text = interp_path.read_text()
    libs_text = libs_path.read_text()

    assert_contains(interp_text, "find_package(Python3", interp_path.name)
    assert_contains(interp_text, "set(PYTHON_EXECUTABLE", interp_path.name)
    assert_contains(interp_text, "set(PYTHONINTERP_FOUND TRUE)", interp_path.name)
    assert_contains(interp_text, "set(PythonInterp_FOUND TRUE)", interp_path.name)

    assert_contains(libs_text, "find_package(Python3", libs_path.name)
    assert_contains(libs_text, "set(PYTHON_LIBRARIES", libs_path.name)
    assert_contains(libs_text, "set(PYTHON_INCLUDE_DIRS", libs_path.name)
    assert_contains(libs_text, "set(PYTHONLIBS_FOUND TRUE)", libs_path.name)
    assert_contains(libs_text, "set(PythonLibs_FOUND TRUE)", libs_path.name)
    assert_contains(cmake_text, "set(PYBIND11_FINDPYTHON OFF", cmake_lists.name)
    assert_contains(cmake_text, "CMAKE_VERSION VERSION_GREATER_EQUAL \"4.0\"", cmake_lists.name)

    print("test_cmake_python_compat: all checks passed")


if __name__ == "__main__":
    main()
