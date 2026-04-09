/* -*- c++ -*- */
/*
 * Helpers for PHYSEC specific framing and coding.
 */

#pragma once

#include <cstddef>
#include <cstdint>
#include <algorithm>
#include <stdexcept>
#include <vector>

#include "physec_conv.h"

namespace gr {
namespace ieee802_11 {
namespace physec {

struct layout {
    int psdu_size = 0;
    int header_bytes = 0;
    int crc_bytes = 0;
    int payload_bytes = 0;
    int protected_data_bits = 0;
    int protected_pad_bits = 0;
    int encoded_protected_bits = 0;
    int payload_bits = 0;
    int tail_bits = 6;
    int pad_bits = 0;
    int total_encoded_bits = 0;
    int total_original_bits = 0;
    int n_sym = 0;

    size_t service_bits = 16;
    size_t header_bits = 0;
    size_t crc_bits = 0;
    size_t header_start = 16;
    size_t header_end = 16;
    size_t payload_start = 16;
    size_t payload_end = 16;
    size_t crc_start = 16;
    size_t crc_end = 16;
    size_t tail_start = 16;
    size_t pad_start = 16;
};

inline layout compute_layout(int psdu_size)
{
    layout result;
    result.psdu_size = psdu_size;

    result.header_bytes = std::min(psdu_size, 24);
    const int remaining_after_header = std::max(0, psdu_size - result.header_bytes);
    result.crc_bytes = std::min(4, remaining_after_header);
    result.payload_bytes =
        std::max(0, psdu_size - result.header_bytes - result.crc_bytes);

    result.header_bits = static_cast<size_t>(result.header_bytes) * 8;
    result.crc_bits = static_cast<size_t>(result.crc_bytes) * 8;
    result.protected_data_bits = static_cast<int>(result.service_bits + result.header_bits + result.crc_bits);
    if (result.protected_data_bits > static_cast<int>(CONV_MESSAGE_BITS)) {
        result.protected_data_bits = static_cast<int>(CONV_MESSAGE_BITS);
    }
    result.protected_pad_bits = static_cast<int>(CONV_MESSAGE_BITS) - result.protected_data_bits;
    result.encoded_protected_bits = static_cast<int>((result.protected_data_bits + static_cast<int>(CONV_TAIL_INPUT_BITS)) * CONV_NUM_POLY);
    result.payload_bits = result.payload_bytes * 8;

    const int64_t raw_bits = static_cast<int64_t>(result.encoded_protected_bits) +
                             result.payload_bits + result.tail_bits;
    result.pad_bits = static_cast<int>((192 - (raw_bits % 192)) % 192);
    result.total_encoded_bits = static_cast<int>(raw_bits + result.pad_bits);
    result.n_sym = result.total_encoded_bits / 192;

    const size_t psdu_bits = static_cast<size_t>(psdu_size) * 8;
    result.header_start = result.service_bits;
    result.header_end = result.header_start + result.header_bits;
    result.payload_start = result.header_end;
    result.payload_end = result.payload_start + result.payload_bits;
    result.crc_start = result.payload_end;
    result.crc_end = result.crc_start + result.crc_bits;
    result.tail_start = result.crc_end;
    result.pad_start = result.tail_start + result.tail_bits;

    result.total_original_bits =
        static_cast<int>(result.service_bits + psdu_bits + result.tail_bits +
                         result.pad_bits);

    return result;
}

} // namespace physec
} // namespace ieee802_11
} // namespace gr
