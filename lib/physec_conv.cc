#include "physec_conv.h"

#include <algorithm>
#include <cstdint>
#include <limits>
#include <stdexcept>
#include <vector>

namespace gr {
namespace ieee802_11 {
namespace physec {

namespace {

class ViterbiCodec {
public:
    ViterbiCodec(int constraint, const std::vector<int>& polynomials);

    std::vector<char> encode(const std::vector<char>& bits) const;
    std::vector<char> decode(const std::vector<char>& bits) const;

private:
    int num_parity_bits() const { return static_cast<int>(polynomials_.size()); }
    void initialize_outputs();
    int next_state(int current_state, int input) const;
    uint32_t output_mask(int current_state, int input) const;

    static int reverse_bits(int num_bits, int input);
    static inline int hamming_distance(uint32_t a, uint32_t b)
    {
        return __builtin_popcount(a ^ b);
    }

    const int constraint_;
    const std::vector<int> polynomials_;
    std::vector<uint32_t> outputs_;
};

int ViterbiCodec::reverse_bits(int num_bits, int input)
{
    int output = 0;
    while (num_bits-- > 0) {
        output = (output << 1) | (input & 1);
        input >>= 1;
    }
    return output;
}

ViterbiCodec::ViterbiCodec(int constraint, const std::vector<int>& polynomials)
    : constraint_(constraint)
    , polynomials_(polynomials)
{
    if (polynomials_.empty()) {
        throw std::invalid_argument("ViterbiCodec: empty polynomial set");
    }
    for (const auto p : polynomials_) {
        if (p <= 0 || p >= (1 << constraint_)) {
            throw std::invalid_argument("ViterbiCodec: invalid polynomial value");
        }
    }
    initialize_outputs();
}

void ViterbiCodec::initialize_outputs()
{
    outputs_.clear();
    outputs_.resize(1 << constraint_);
    for (int i = 0; i < static_cast<int>(outputs_.size()); ++i) {
        uint32_t pattern = 0;
        for (int j = 0; j < num_parity_bits(); ++j) {
            int polynomial = reverse_bits(constraint_, polynomials_[j]);
            int input = i;
            int output = 0;
            for (int k = 0; k < constraint_; ++k) {
                output ^= (input & 1) & (polynomial & 1);
                polynomial >>= 1;
                input >>= 1;
            }
            pattern |= (static_cast<uint32_t>(output & 0x1) << j);
        }
        outputs_[i] = pattern;
    }
}

int ViterbiCodec::next_state(int current_state, int input) const
{
    return (current_state >> 1) | (input << (constraint_ - 2));
}

uint32_t ViterbiCodec::output_mask(int current_state, int input) const
{
    return outputs_.at(current_state | (input << (constraint_ - 1)));
}

std::vector<char> ViterbiCodec::encode(const std::vector<char>& bits) const
{
    std::vector<char> encoded;
    encoded.reserve((bits.size() + static_cast<size_t>(constraint_ - 1)) *
                    static_cast<size_t>(num_parity_bits()));
    int state = 0;
    for (char c : bits) {
        int input = (c & 0x1);
        uint32_t mask = output_mask(state, input);
        for (int j = 0; j < num_parity_bits(); ++j) {
            encoded.push_back(static_cast<char>((mask >> j) & 0x1));
        }
        state = next_state(state, input);
    }
    for (int i = 0; i < constraint_ - 1; ++i) {
        uint32_t mask = output_mask(state, 0);
        for (int j = 0; j < num_parity_bits(); ++j) {
            encoded.push_back(static_cast<char>((mask >> j) & 0x1));
        }
        state = next_state(state, 0);
    }
    return encoded;
}

std::vector<char> ViterbiCodec::decode(const std::vector<char>& bits) const
{
    if (bits.empty()) {
        return {};
    }

    const int num_states = 1 << (constraint_ - 1);
    const size_t steps =
        (bits.size() + static_cast<size_t>(num_parity_bits()) - 1) / num_parity_bits();
    const int inf_metric = std::numeric_limits<int>::max() / 4;

    std::vector<int> path_metrics(num_states, inf_metric);
    path_metrics.front() = 0;
    std::vector<uint16_t> decisions(steps * static_cast<size_t>(num_states), 0);

    for (size_t step = 0; step < steps; ++step) {
        const size_t base = step * static_cast<size_t>(num_parity_bits());
        uint32_t received = 0;
        for (int j = 0; j < num_parity_bits(); ++j) {
            const size_t idx = base + static_cast<size_t>(j);
            if (idx < bits.size() && (bits[idx] & 0x1)) {
                received |= (1u << j);
            }
        }

        std::vector<int> new_metrics(num_states, inf_metric);
        for (int state = 0; state < num_states; ++state) {
            const int input = state >> (constraint_ - 2);
            // Predecessor states when appending the current decision bit.
            const int prev0 = (state << 1) & (num_states - 1);
            const int prev1 = prev0 | 1;

            int metric0 = path_metrics[prev0];
            if (metric0 < inf_metric) {
                const uint32_t expected0 = output_mask(prev0, input);
                metric0 += hamming_distance(received, expected0);
            }

            int metric1 = path_metrics[prev1];
            if (metric1 < inf_metric) {
                const uint32_t expected1 = output_mask(prev1, input);
                metric1 += hamming_distance(received, expected1);
            }

            if (metric0 <= metric1) {
                new_metrics[state] = metric0;
                decisions[step * static_cast<size_t>(num_states) + state] =
                    static_cast<uint16_t>(prev0);
            } else {
                new_metrics[state] = metric1;
                decisions[step * static_cast<size_t>(num_states) + state] =
                    static_cast<uint16_t>(prev1);
            }
        }
        path_metrics.swap(new_metrics);
    }

    int best_state = static_cast<int>(std::min_element(path_metrics.begin(), path_metrics.end()) -
                                      path_metrics.begin());
    std::vector<char> decoded(steps, 0);
    for (int step = static_cast<int>(steps) - 1; step >= 0; --step) {
        decoded[static_cast<size_t>(step)] =
            static_cast<char>((best_state >> (constraint_ - 2)) & 0x1);
        best_state =
            decisions[static_cast<size_t>(step) * static_cast<size_t>(num_states) + best_state];
    }

    if (decoded.size() > static_cast<size_t>(constraint_ - 1)) {
        decoded.resize(decoded.size() - static_cast<size_t>(constraint_ - 1));
    } else {
        decoded.clear();
    }

    return decoded;
}

std::vector<int> build_polynomials()
{
    // Rate-1/15 generator set for K=7 selected with a deterministic
    // free-distance search (tools/conv_poly_search.py).
    //
    // Design objective: maximize d_free for low-rate convolutional coding,
    // following the maximum-free-distance criterion used in the
    // CDMA combined coding/spreading literature
    // (Frenger et al., VTC 1998, DOI: 10.1109/VETEC.1998.686209).
    return {
        0b0101011,
        0b0101101,
        0b1001111,
        0b1010101,
        0b1010111,
        0b1011011,
        0b1011101,
        0b1011111,
        0b1100111,
        0b1101011,
        0b1110011,
        0b1110101,
        0b1111001,
        0b1111011,
        0b1111111
    };
}

ViterbiCodec& codec()
{
    static ViterbiCodec instance(static_cast<int>(CONV_CONSTRAINT), build_polynomials());
    return instance;
}

} // namespace

std::vector<char> conv_encode(const std::vector<char>& message_bits,
                              std::size_t message_len)
{
    if (message_len > CONV_MESSAGE_BITS) {
        throw std::runtime_error("conv_encode: message length exceeds capacity");
    }
    std::vector<char> sanitized(message_len, 0);
    const std::size_t limit = std::min(message_len, message_bits.size());
    for (std::size_t i = 0; i < limit; ++i) {
        sanitized[i] = static_cast<char>(message_bits[i] & 0x1);
    }
    return codec().encode(sanitized);
}

std::vector<char> conv_decode(const std::vector<char>& code_bits,
                              std::size_t message_len)
{
    std::vector<char> sanitized(code_bits.size(), 0);
    for (std::size_t i = 0; i < code_bits.size(); ++i) {
        sanitized[i] = static_cast<char>(code_bits[i] & 0x1);
    }
    auto dec = codec().decode(sanitized);
    if (message_len < dec.size()) {
        dec.resize(message_len);
    }
    return dec;
}

} // namespace physec
} // namespace ieee802_11
} // namespace gr
