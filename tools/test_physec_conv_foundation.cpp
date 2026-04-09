#include "physec_conv.h"

#include <iostream>
#include <stdexcept>
#include <vector>

using namespace gr::ieee802_11::physec;

namespace {

bool expect_true(bool condition, const char* message)
{
    if (!condition) {
        std::cerr << "FAIL: " << message << std::endl;
        return false;
    }
    return true;
}

std::vector<char> build_message(std::size_t len)
{
    std::vector<char> bits(len, 0);
    for (std::size_t i = 0; i < len; ++i) {
        bits[i] = static_cast<char>(((i * 7) + 3) % 2);
    }
    return bits;
}

bool check_roundtrip(std::size_t len)
{
    bool ok = true;
    const std::vector<char> message = build_message(len);
    const std::vector<char> encoded = conv_encode(message, len);
    const std::vector<char> decoded = conv_decode(encoded, len);

    ok &= expect_true(encoded.size() == (len + CONV_TAIL_INPUT_BITS) * CONV_NUM_POLY,
                      "encoded size follows (k + tail) * n");
    ok &= expect_true(decoded.size() == len, "decoded size matches input length");

    for (std::size_t i = 0; i < len; ++i) {
        ok &= expect_true(decoded[i] == (message[i] & 0x1), "decoded bit matches original");
    }
    return ok;
}

bool check_capacity_guard()
{
    bool threw = false;
    try {
        const std::vector<char> message(CONV_MESSAGE_BITS + 1, 0);
        static_cast<void>(conv_encode(message, message.size()));
    } catch (const std::runtime_error&) {
        threw = true;
    }
    return expect_true(threw, "conv_encode rejects oversized message");
}

} // namespace

int main()
{
    bool ok = true;
    ok &= check_roundtrip(1);
    ok &= check_roundtrip(13);
    ok &= check_roundtrip(80);
    ok &= check_roundtrip(CONV_MESSAGE_BITS);
    ok &= check_capacity_guard();

    if (!ok) {
        return 1;
    }

    std::cout << "test_physec_conv_foundation: all checks passed" << std::endl;
    return 0;
}
