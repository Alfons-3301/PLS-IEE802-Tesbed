#pragma once

#include <cstddef>
#include <vector>

namespace gr {
namespace ieee802_11 {
namespace physec {

constexpr std::size_t CONV_MESSAGE_BITS = 240;
constexpr std::size_t CONV_NUM_POLY = 15;
constexpr std::size_t CONV_CONSTRAINT = 7;
constexpr std::size_t CONV_TAIL_INPUT_BITS = CONV_CONSTRAINT - 1;
constexpr std::size_t CONV_CODEWORD_BITS = (CONV_MESSAGE_BITS + CONV_TAIL_INPUT_BITS) * CONV_NUM_POLY;

std::vector<char> conv_encode(const std::vector<char>& message_bits,
                              std::size_t message_len);

std::vector<char> conv_decode(const std::vector<char>& code_bits,
                              std::size_t message_len);

} // namespace physec
} // namespace ieee802_11
} // namespace gr
