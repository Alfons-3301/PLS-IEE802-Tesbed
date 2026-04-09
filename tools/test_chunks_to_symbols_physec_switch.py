#!/usr/bin/env python3

from pathlib import Path


def main() -> None:
    repo_root = Path(__file__).resolve().parents[1]
    source = (repo_root / "lib" / "chunks_to_symbols_impl.cc").read_text()

    if "case PHYSEC_QAM16_1_32:" not in source:
        raise AssertionError("PHYSEC case missing in chunks_to_symbols switch")

    qam16_block = """case QAM16_1_2:
    case QAM16_3_4:
    case PHYSEC_QAM16_1_32:
        d_mapping = d_16qam;
        break;"""

    if qam16_block not in source:
        raise AssertionError(
            "PHYSEC case is not grouped with QAM16 mapping as expected"
        )

    print("test_chunks_to_symbols_physec_switch: all checks passed")


if __name__ == "__main__":
    main()
