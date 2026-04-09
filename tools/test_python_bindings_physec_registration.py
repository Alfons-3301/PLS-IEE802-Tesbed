#!/usr/bin/env python3

from pathlib import Path


def assert_contains(text: str, needle: str, context: str) -> None:
    if needle not in text:
        raise AssertionError(f"missing '{needle}' in {context}")


def main() -> None:
    repo_root = Path(__file__).resolve().parents[1]
    bindings_dir = repo_root / "python" / "bindings"

    binding_files = {
        "physec_decode_mac_python.cc": {
            "header": "#include <ieee802_11/physec_decode_mac.h>",
            "pydoc": "#include <physec_decode_mac_pydoc.h>",
            "func": "void bind_physec_decode_mac(py::module& m)",
        },
        "physec_mac_python.cc": {
            "header": "#include <ieee802_11/physec_mac.h>",
            "pydoc": "#include <physec_mac_pydoc.h>",
            "func": "void bind_physec_mac(py::module& m)",
        },
        "physec_mac_debug_python.cc": {
            "header": "#include <ieee802_11/physec_mac_debug.h>",
            "pydoc": "#include <physec_mac_debug_pydoc.h>",
            "func": "void bind_physec_mac_debug(py::module& m)",
        },
        "physec_mapper_python.cc": {
            "header": "#include <ieee802_11/physec_mapper.h>",
            "pydoc": "#include <physec_mapper_pydoc.h>",
            "func": "void bind_physec_mapper(py::module& m)",
        },
        "physec_frame_equalizer_python.cc": {
            "header": "#include <ieee802_11/physec_frame_equalizer.h>",
            "func": "void bind_physec_frame_equalizer(py::module& m)",
        },
        "physec_length_tag_rewriter_python.cc": {
            "header": "#include <ieee802_11/physec_length_tag_rewriter.h>",
            "func": "void bind_physec_length_tag_rewriter(py::module& m)",
        },
    }

    cmake_text = (bindings_dir / "CMakeLists.txt").read_text()
    pybind_text = (bindings_dir / "python_bindings.cc").read_text()

    for filename, checks in binding_files.items():
        file_text = (bindings_dir / filename).read_text()
        assert_contains(file_text, checks["header"], filename)
        if "pydoc" in checks:
            assert_contains(file_text, checks["pydoc"], filename)
        assert_contains(file_text, checks["func"], filename)
        if filename == "physec_decode_mac_python.cc":
            assert_contains(file_text, 'py::arg("drop_bad_crc") = true,', filename)
        assert_contains(cmake_text, filename, "python/bindings/CMakeLists.txt")

    for symbol in (
        "void bind_physec_decode_mac(py::module& m);",
        "void bind_physec_mac_debug(py::module& m);",
        "void bind_physec_mac(py::module& m);",
        "void bind_physec_mapper(py::module& m);",
        "void bind_physec_frame_equalizer(py::module& m);",
        "void bind_physec_length_tag_rewriter(py::module& m);",
        "bind_physec_decode_mac(m);",
        "bind_physec_mac_debug(m);",
        "bind_physec_mac(m);",
        "bind_physec_mapper(m);",
        "bind_physec_frame_equalizer(m);",
        "bind_physec_length_tag_rewriter(m);",
    ):
        assert_contains(pybind_text, symbol, "python_bindings.cc")

    mapper_bind_text = (bindings_dir / "mapper_python.cc").read_text()
    assert_contains(
        mapper_bind_text,
        '.value("PHYSEC_QAM16_1_32", ::gr::ieee802_11::PHYSEC_QAM16_1_32) // 8',
        "python/bindings/mapper_python.cc",
    )

    docstring_dir = bindings_dir / "docstrings"
    doc_templates = {
        "physec_decode_mac_pydoc_template.h": "__doc_gr_ieee802_11_physec_decode_mac_make",
        "physec_mac_debug_pydoc_template.h": "__doc_gr_ieee802_11_physec_mac_debug_make",
        "physec_mac_pydoc_template.h": "__doc_gr_ieee802_11_physec_mac_make",
        "physec_mapper_pydoc_template.h": "__doc_gr_ieee802_11_physec_mapper_make",
    }
    for filename, marker in doc_templates.items():
        text = (docstring_dir / filename).read_text()
        assert_contains(text, marker, filename)

    print("test_python_bindings_physec_registration: all checks passed")


if __name__ == "__main__":
    main()
