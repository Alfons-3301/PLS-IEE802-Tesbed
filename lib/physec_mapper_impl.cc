/*
 * SPDX-License-Identifier: GPL-3.0-or-later
 */

#include <ieee802_11/physec_mapper.h>

#include "physec_utils.h"
#include "utils.h"

#include <gnuradio/io_signature.h>

#include <cassert>
#include <cstdlib>
#include <cstring>
#include <vector>
#include <fstream>
#include <string>

using namespace gr::ieee802_11;

namespace {

std::vector<char> scramble_bits(const std::vector<char>& in, uint8_t initial_state)
{
    std::vector<char> out(in.size(), 0);
    int state = initial_state;

    for (size_t i = 0; i < in.size(); ++i) {
        const int feedback = ((state & 0x40) ? 1 : 0) ^ ((state & 0x08) ? 1 : 0);
        out[i] = static_cast<char>(feedback ^ (in[i] & 0x1));
        state = ((state << 1) & 0x7e) | feedback;
    }

    return out;
}

} // namespace

class physec_mapper_impl : public physec_mapper
{
public:
    static const int DATA_CARRIERS = 48;

    explicit physec_mapper_impl(bool debug)
        : gr::block("physec_mapper",
                    gr::io_signature::make(0, 0, 0),
                    gr::io_signature::make(1, 1, sizeof(char))),
          d_symbols_offset(0),
          d_symbols(nullptr),
          d_scrambler(1),
          d_ofdm(PHYSEC_QAM16_1_32)
    {
        (void)debug;
        message_port_register_in(pmt::mp("in"));
    }

    ~physec_mapper_impl() override { std::free(d_symbols); }

    int general_work(int noutput_items,
                     gr_vector_int&,
                     gr_vector_const_void_star&,
                     gr_vector_void_star& output_items) override
    {
        unsigned char* out = static_cast<unsigned char*>(output_items[0]);

        while (!d_symbols_offset) {
            pmt::pmt_t msg(delete_head_nowait(pmt::intern("in")));
            if (!msg.get()) {
                return 0;
            }

            if (!pmt::is_pair(msg)) {
                continue;
            }

            gr::thread::scoped_lock lock(d_mutex);

            const int psdu_length = pmt::blob_length(pmt::cdr(msg));
            const char* psdu = static_cast<const char*>(pmt::blob_data(pmt::cdr(msg)));

            physec::layout layout = physec::compute_layout(psdu_length);
            if (layout.n_sym <= 0 || layout.total_encoded_bits <= 0) {
                throw std::runtime_error("invalid PHYSEC layout");
            }

            std::vector<char> original_bits(layout.total_original_bits, 0);

            size_t bit_index = layout.service_bits;
            for (int byte = 0; byte < psdu_length; ++byte) {
                const uint8_t value = static_cast<uint8_t>(psdu[byte]);
                for (int b = 0; b < 8; ++b) {
                    original_bits[bit_index++] =
                        static_cast<char>((value >> b) & 0x1);
                }
            }

            std::vector<char> scrambled_bits =
                scramble_bits(original_bits, d_scrambler ? d_scrambler : 1);
            d_scrambler++;
            if (d_scrambler > 127) {
                d_scrambler = 1;
            }

            std::vector<char> protected_bits(scrambled_bits.begin(),
                                             scrambled_bits.begin() + layout.protected_data_bits);
            std::vector<char> encoded_protected =
                physec::conv_encode(protected_bits, static_cast<size_t>(layout.protected_data_bits));

            static int dump_counter = 0;
            if (dump_counter < 5) {
                std::ofstream dbg_prot("/tmp/physec_mapper_protected_" + std::to_string(dump_counter) + ".bin", std::ios::binary);
                dbg_prot.write(reinterpret_cast<const char*>(protected_bits.data()), protected_bits.size());
                std::ofstream dbg_enc("/tmp/physec_mapper_encoded_" + std::to_string(dump_counter) + ".bin", std::ios::binary);
                dbg_enc.write(reinterpret_cast<const char*>(encoded_protected.data()), encoded_protected.size());
                std::ofstream dbg_scr("/tmp/physec_mapper_scrambled_" + std::to_string(dump_counter) + ".bin", std::ios::binary);
                dbg_scr.write(reinterpret_cast<const char*>(scrambled_bits.data()), scrambled_bits.size());
                ++dump_counter;
            }

            std::vector<char> encoded_bits(layout.total_encoded_bits, 0);
            size_t encoded_index = 0;

            for (const auto bit : encoded_protected) {
                encoded_bits[encoded_index++] = static_cast<char>(bit & 0x1);
            }

            for (size_t i = static_cast<size_t>(layout.protected_data_bits);
                 i < scrambled_bits.size();
                 ++i) {
                encoded_bits[encoded_index++] =
                    static_cast<char>(scrambled_bits[i] & 0x1);
            }

            assert(encoded_index == encoded_bits.size());

            std::vector<char> interleaved_bits(layout.total_encoded_bits, 0);
            frame_param frame(d_ofdm, psdu_length);
            frame.n_sym = layout.n_sym;
            frame.n_pad = layout.pad_bits;
            frame.n_encoded_bits = layout.total_encoded_bits;
            frame.n_data_bits = layout.total_original_bits;

            interleave(encoded_bits.data(), interleaved_bits.data(), frame, d_ofdm);

            std::vector<char> symbols(layout.n_sym * DATA_CARRIERS, 0);
            split_symbols(interleaved_bits.data(), symbols.data(), frame, d_ofdm);

            d_symbols_len = layout.n_sym * DATA_CARRIERS;
            d_symbols = static_cast<char*>(std::calloc(d_symbols_len, 1));
            std::memcpy(d_symbols, symbols.data(), d_symbols_len);

            const pmt::pmt_t srcid = pmt::string_to_symbol(alias());
            add_item_tag(0,
                         nitems_written(0),
                         pmt::string_to_symbol("packet_len"),
                         pmt::from_long(d_symbols_len),
                         srcid);
            add_item_tag(0,
                         nitems_written(0),
                         pmt::mp("psdu_len"),
                         pmt::from_long(psdu_length),
                         srcid);
            add_item_tag(0,
                         nitems_written(0),
                         pmt::mp("encoding"),
                         pmt::from_long(PHYSEC_QAM16_1_32),
                         srcid);

            break;
        }

        const int produced = std::min(noutput_items, d_symbols_len - d_symbols_offset);
        std::memcpy(out, d_symbols + d_symbols_offset, produced);
        d_symbols_offset += produced;

        if (d_symbols_offset == d_symbols_len) {
            d_symbols_offset = 0;
            std::free(d_symbols);
            d_symbols = nullptr;
        }

        return produced;
    }

private:
    uint8_t d_scrambler;
    char* d_symbols;
    int d_symbols_offset;
    int d_symbols_len;
    ofdm_param d_ofdm;
    gr::thread::mutex d_mutex;
};

physec_mapper::sptr physec_mapper::make(bool debug)
{
    return gnuradio::get_initial_sptr(new physec_mapper_impl(debug));
}
