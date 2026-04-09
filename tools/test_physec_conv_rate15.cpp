#include "physec_conv.h"

#include <cstdint>
#include <iostream>
#include <random>
#include <vector>

using gr::ieee802_11::physec::CONV_NUM_POLY;
using gr::ieee802_11::physec::CONV_CONSTRAINT;
using gr::ieee802_11::physec::CONV_TAIL_INPUT_BITS;
using gr::ieee802_11::physec::conv_decode;
using gr::ieee802_11::physec::conv_encode;

namespace {

bool roundtrip_length(std::size_t length)
{
    std::mt19937 rng(static_cast<uint32_t>(length + 1337));
    std::uniform_int_distribution<int> bitdist(0, 1);

    std::vector<char> input(length, 0);
    for (auto& bit : input) {
        bit = static_cast<char>(bitdist(rng));
    }

    const std::vector<char> encoded = conv_encode(input, length);
    const std::size_t expected_size =
        (length + CONV_TAIL_INPUT_BITS) * CONV_NUM_POLY;
    if (encoded.size() != expected_size) {
        std::cerr << "Unexpected encoded size for length=" << length
                  << " got=" << encoded.size() << " expected=" << expected_size
                  << std::endl;
        return false;
    }

    const std::vector<char> decoded = conv_decode(encoded, length);
    if (decoded.size() != length) {
        std::cerr << "Unexpected decoded size for length=" << length
                  << " got=" << decoded.size() << std::endl;
        return false;
    }

    if (decoded != input) {
        std::cerr << "Round-trip mismatch for length=" << length << std::endl;
        return false;
    }

    return true;
}

} // namespace

int main()
{
    if (CONV_CONSTRAINT != 7) {
        std::cerr << "Expected K=7 constraint length, got CONV_CONSTRAINT="
                  << CONV_CONSTRAINT << std::endl;
        return 1;
    }

    if (CONV_NUM_POLY != 15) {
        std::cerr << "Expected rate-1/15 code, got CONV_NUM_POLY=" << CONV_NUM_POLY
                  << std::endl;
        return 1;
    }

    const std::vector<std::size_t> lengths = { 0, 1, 7, 64, 127, 240 };
    for (const auto len : lengths) {
        if (!roundtrip_length(len)) {
            return 1;
        }
    }

    std::cout << "physec_conv rate-1/15 self-test passed" << std::endl;
    return 0;
}
