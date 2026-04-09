#!/usr/bin/env python3

from pathlib import Path


def assert_contains(text: str, needle: str, context: str) -> None:
    if needle not in text:
        raise AssertionError(f"missing '{needle}' in {context}")


def main() -> None:
    repo_root = Path(__file__).resolve().parents[1]
    path = repo_root / "tools" / "install_radioconda.sh"
    text = path.read_text()

    assert_contains(text, "--env-name <name>", path.name)
    assert_contains(text, 'CONDA_ENV_NAME="radioconda"', path.name)
    assert_contains(text, "conda activate", path.name)
    assert_contains(text, "install_missing_conda_dependencies()", path.name)
    assert_contains(text, "mamba", path.name)
    assert_contains(text, "https://github.com/bastibl/gr-foo.git", path.name)
    assert_contains(text, "gnuradio=3.10", path.name)
    assert_contains(text, "boost-cpp", path.name)
    assert_contains(text, "libboost-devel", path.name)
    assert_contains(text, "has_gr_foo_install()", path.name)
    assert_contains(text, "Detected existing gr-foo installation", path.name)
    assert_contains(text, "build_oot_module()", path.name)
    assert_contains(text, "-DPYBIND11_FINDPYTHON=OFF", path.name)
    assert_contains(text, "grcc -d", path.name)
    assert_contains(text, "--skip-gr-foo", path.name)
    assert_contains(text, "--skip-conda-install", path.name)
    assert_contains(text, "--skip-grcc", path.name)

    print("test_install_radioconda_script: all checks passed")


if __name__ == "__main__":
    main()
