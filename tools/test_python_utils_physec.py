#!/usr/bin/env python3

import importlib.util
from pathlib import Path


def load_utils_module():
    repo_root = Path(__file__).resolve().parents[1]
    module_path = repo_root / "python" / "utils.py"
    spec = importlib.util.spec_from_file_location("ieee80211_utils", module_path)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    return module


def main():
    utils = load_utils_module()

    assert utils.encoding_to_parameters(8) == (4, 192, 6)
    assert utils.encoding_to_parameters(0) == (1, 48, 24)

    payloads = [0, 1, 2, 7, 31, 127, 255]
    for payload in payloads:
        symbols = utils.payload_to_symbols(payload, 8)
        recovered_payload = utils.symbols_to_payload(symbols, 8)
        # The inverse chooses the first valid payload for a symbol count, so the
        # mapping is canonical but not one-to-one.
        assert utils.payload_to_symbols(recovered_payload, 8) == symbols
        assert utils.payload_to_samples(payload, 8) == symbols * 80 + 1

    assert utils.symbols_to_payload(31, 8) == 10
    assert utils.symbols_to_payload(32, 8) == 34

    for symbols in (5, 6, 10, 30):
        try:
            utils.symbols_to_payload(symbols, 8)
            raise AssertionError(
                "expected ValueError for non-invertible PHYSEC symbol count"
            )
        except ValueError:
            pass

    print("test_python_utils_physec: all checks passed")


if __name__ == "__main__":
    main()
