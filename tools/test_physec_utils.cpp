#include "physec_utils.h"

#include <algorithm>
#include <iostream>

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

bool check_layout_math(int psdu_size)
{
    const layout l = compute_layout(psdu_size);
    bool ok = true;

    const int header_bytes = std::min(psdu_size, 24);
    const int crc_bytes = std::min(4, std::max(0, psdu_size - header_bytes));
    const int payload_bytes = std::max(0, psdu_size - header_bytes - crc_bytes);
    const int payload_bits = payload_bytes * 8;

    const int protected_raw = static_cast<int>(l.service_bits + header_bytes * 8 + crc_bytes * 8);
    const int expected_protected_data = std::min(protected_raw, static_cast<int>(CONV_MESSAGE_BITS));
    const int expected_protected_pad =
        static_cast<int>(CONV_MESSAGE_BITS) - expected_protected_data;
    const int expected_encoded_protected = static_cast<int>(
        (expected_protected_data + static_cast<int>(CONV_TAIL_INPUT_BITS)) * CONV_NUM_POLY);

    const int64_t raw_bits =
        static_cast<int64_t>(expected_encoded_protected) + payload_bits + l.tail_bits;
    const int expected_pad = static_cast<int>((192 - (raw_bits % 192)) % 192);
    const int expected_total_encoded = static_cast<int>(raw_bits + expected_pad);
    const int expected_symbols = expected_total_encoded / 192;
    const int expected_total_original =
        static_cast<int>(l.service_bits + static_cast<size_t>(psdu_size) * 8 +
                         static_cast<size_t>(l.tail_bits + l.pad_bits));

    ok &= expect_true(l.header_bytes == header_bytes, "header bytes accounting");
    ok &= expect_true(l.crc_bytes == crc_bytes, "crc bytes accounting");
    ok &= expect_true(l.payload_bytes == payload_bytes, "payload bytes accounting");
    ok &= expect_true(l.protected_data_bits == expected_protected_data,
                      "protected_data_bits accounting");
    ok &= expect_true(l.protected_pad_bits == expected_protected_pad,
                      "protected_pad_bits accounting");
    ok &= expect_true(l.encoded_protected_bits == expected_encoded_protected,
                      "encoded_protected_bits accounting");
    ok &= expect_true(l.pad_bits == expected_pad, "layout pad bit accounting");
    ok &= expect_true(l.total_encoded_bits == expected_total_encoded,
                      "layout encoded bit accounting");
    ok &= expect_true(l.n_sym == expected_symbols, "layout symbol accounting");
    ok &= expect_true(l.total_original_bits == expected_total_original,
                      "layout original bit accounting");
    return ok;
}

bool check_conv_bounds()
{
    bool ok = true;
    const layout l_small = compute_layout(0);
    ok &= expect_true(l_small.protected_data_bits == static_cast<int>(l_small.service_bits),
                      "service-only frame protected bits");
    ok &= expect_true(l_small.protected_pad_bits ==
                          static_cast<int>(CONV_MESSAGE_BITS - l_small.service_bits),
                      "service-only frame protected pad");

    const layout l_large = compute_layout(2048);
    ok &= expect_true(l_large.protected_data_bits == static_cast<int>(CONV_MESSAGE_BITS),
                      "protected data bits clamp to CONV_MESSAGE_BITS");
    ok &= expect_true(l_large.protected_pad_bits == 0, "no protected pad at clamp limit");
    return ok;
}

} // namespace

int main()
{
    bool ok = true;

    ok &= check_layout_math(0);
    ok &= check_layout_math(24);
    ok &= check_layout_math(28);
    ok &= check_layout_math(40);
    ok &= check_layout_math(255);
    ok &= check_conv_bounds();

    if (!ok) {
        return 1;
    }

    std::cout << "test_physec_utils: all checks passed" << std::endl;
    return 0;
}
