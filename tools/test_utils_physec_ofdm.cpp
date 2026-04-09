#include "utils.h"
#include "physec_utils.h"

#include <cmath>
#include <iostream>

using gr::ieee802_11::PHYSEC_QAM16_1_32;
using gr::ieee802_11::QAM64_3_4;

int main()
{
    ofdm_param legacy(QAM64_3_4);
    if (legacy.n_dbps != 216) {
        std::cerr << "legacy n_dbps mismatch" << std::endl;
        return 1;
    }

    ofdm_param physec(PHYSEC_QAM16_1_32);
    if (physec.n_bpsc != 4 || physec.n_cbps != 192 || physec.n_dbps != 6) {
        std::cerr << "physec OFDM parameters mismatch" << std::endl;
        return 1;
    }
    if (physec.rate_field != 0x06) {
        std::cerr << "physec rate_field mismatch" << std::endl;
        return 1;
    }

    frame_param frame(physec, 40);
    const auto layout = gr::ieee802_11::physec::compute_layout(40);
    if (frame.n_sym != layout.n_sym) {
        std::cerr << "frame symbol count mismatch for physec layout mode" << std::endl;
        return 1;
    }
    if (frame.n_pad != layout.pad_bits) {
        std::cerr << "frame pad bits mismatch for physec layout mode" << std::endl;
        return 1;
    }
    if (frame.n_encoded_bits != layout.total_encoded_bits) {
        std::cerr << "frame encoded bits mismatch for physec layout mode" << std::endl;
        return 1;
    }
    if (frame.n_data_bits != layout.total_original_bits) {
        std::cerr << "frame data bits mismatch for physec layout mode" << std::endl;
        return 1;
    }

    std::cout << "test_utils_physec_ofdm: all checks passed" << std::endl;
    return 0;
}
