/*
 * SPDX-License-Identifier: GPL-3.0-or-later
 */

#include "equalizer/base.h"
#include "equalizer/comb.h"
#include "equalizer/lms.h"
#include "equalizer/ls.h"
#include "equalizer/sta.h"
#include "physec_frame_equalizer_impl.h"
#include "physec_utils.h"
#include "utils.h"

#include <gnuradio/io_signature.h>
#include <algorithm>
#include <iostream>

namespace gr {
namespace ieee802_11 {

// -----------------------------------------------------------------------------
// DEBUG OVERRIDES (hard-coded; no header/API changes)
// Force PHYSEC encoding and fixed PSDU length (bytes).
// Configure physec::PHYSEC_DEBUG_PSDU_LEN in utils.h for the desired jumbo size.
// -----------------------------------------------------------------------------
namespace {
    constexpr bool DEBUG_FORCE_PHYSEC = true; // <<< DEBUG: force on/off
}

physec_frame_equalizer::sptr physec_frame_equalizer::make(Equalizer algo,
                                                          double freq,
                                                          double bw,
                                                          bool log,
                                                          bool debug,
                                                          bool filter_non_physec)
{
    return gnuradio::make_block_sptr<physec_frame_equalizer_impl>(
        algo, freq, bw, log, debug, filter_non_physec);
}

physec_frame_equalizer_impl::physec_frame_equalizer_impl(Equalizer algo,
                                                         double freq,
                                                         double bw,
                                                         bool log,
                                                         bool debug,
                                                         bool filter_non_physec)
    : gr::block("physec_frame_equalizer",
                gr::io_signature::make(1, 1, 64 * sizeof(gr_complex)),
                gr::io_signature::make(1, 1, 48)),
      d_equalizer(nullptr),
      d_debug(debug),
      d_log(log),
      d_current_symbol(0),
      d_filter_non_physec(filter_non_physec),
      d_freq(freq),
      d_freq_offset_from_synclong(0.0),
      d_bw(bw),
      d_er(0.0),
      d_epsilon0(0.0),
      d_frame_bytes(0),
      d_frame_symbols(0),
      d_frame_encoding(0)
{
    message_port_register_out(pmt::mp("symbols"));

    d_bpsk = constellation_bpsk::make();
    d_qpsk = constellation_qpsk::make();
    d_16qam = constellation_16qam::make();
    d_64qam = constellation_64qam::make();
    d_frame_mod = d_bpsk;

    std::fill(std::begin(d_prev_pilots), std::end(d_prev_pilots), gr_complex(0, 0));
    d_last_frame_bytes = 0;
    d_last_frame_valid = false;
    d_last_frame_encoding = Encoding::BPSK_1_2;

    set_tag_propagation_policy(TPP_DONT);
    set_algorithm(algo);
}

physec_frame_equalizer_impl::~physec_frame_equalizer_impl()
{
    gr::thread::scoped_lock lock(d_mutex);
    delete d_equalizer;
}

void physec_frame_equalizer_impl::set_algorithm(Equalizer algo)
{
    gr::thread::scoped_lock lock(d_mutex);
    delete d_equalizer;

    switch (algo) {
    case COMB:
        d_equalizer = new equalizer::comb();
        break;
    case LS:
        d_equalizer = new equalizer::ls();
        break;
    case LMS:
        d_equalizer = new equalizer::lms();
        break;
    case STA:
        d_equalizer = new equalizer::sta();
        break;
    default:
        throw std::runtime_error("physec_frame_equalizer: algorithm not implemented");
    }
}

void physec_frame_equalizer_impl::set_bandwidth(double bw)
{
    gr::thread::scoped_lock lock(d_mutex);
    d_bw = bw;
}

void physec_frame_equalizer_impl::set_frequency(double freq)
{
    gr::thread::scoped_lock lock(d_mutex);
    d_freq = freq;
}

void physec_frame_equalizer_impl::forecast(int noutput_items,
                                           gr_vector_int& ninput_items_required)
{
    ninput_items_required[0] = noutput_items;
}

int physec_frame_equalizer_impl::general_work(int noutput_items,
                                              gr_vector_int& ninput_items,
                                              gr_vector_const_void_star& input_items,
                                              gr_vector_void_star& output_items)
{
    gr::thread::scoped_lock lock(d_mutex);

    const gr_complex* in = static_cast<const gr_complex*>(input_items[0]);
    uint8_t* out = static_cast<uint8_t*>(output_items[0]);

    int i = 0;
    int o = 0;
    gr_complex current_symbol[64];
    gr_complex carriers[48];
    uint8_t sig_bits[48]; // temp storage for SIGNAL (symbol 2) bits

    while ((i < ninput_items[0]) && (o < noutput_items)) {
        get_tags_in_window(d_tags, 0, i, i + 1, pmt::string_to_symbol("wifi_start"));
        if (!d_tags.empty()) {
            // reset per-frame state on new start
            d_current_symbol = 0;
            d_frame_symbols = 0;
            d_frame_mod = d_bpsk;

            d_freq_offset_from_synclong =
                pmt::to_double(d_tags.front().value) * d_bw / (2 * M_PI);
            d_epsilon0 =
                pmt::to_double(d_tags.front().value) * d_bw / (2 * M_PI * d_freq);
            d_er = 0.0;
        }

        // Don't process beyond expected data symbols (data symbols start at 3)
        if (d_current_symbol > (d_frame_symbols + 2)) {
            i++;
            continue;
        }

        std::memcpy(current_symbol, in + i * 64, 64 * sizeof(gr_complex));

        // per-symbol residual CFO correction (beta removed later)
        for (int k = 0; k < 64; k++) {
            current_symbol[k] *= exp(gr_complex(0,
                                                2 * M_PI * d_current_symbol * 80 *
                                                    (d_epsilon0 + d_er) * (k - 32) / 64));
        }

        gr_complex polarity = equalizer::base::POLARITY[(d_current_symbol - 2) % 127];

        double beta;
        if (d_current_symbol < 2) {
            beta = arg(current_symbol[11] - current_symbol[25] + current_symbol[39] +
                       current_symbol[53]);
        } else {
            beta = arg((current_symbol[11] * polarity) + (current_symbol[39] * polarity) +
                       (current_symbol[25] * polarity) + (current_symbol[53] * -polarity));
        }

        double er = arg((conj(d_prev_pilots[0]) * current_symbol[11] * polarity) +
                        (conj(d_prev_pilots[1]) * current_symbol[25] * polarity) +
                        (conj(d_prev_pilots[2]) * current_symbol[39] * polarity) +
                        (conj(d_prev_pilots[3]) * current_symbol[53] * -polarity));

        er *= d_bw / (2 * M_PI * d_freq * 80);

        if (d_current_symbol < 2) {
            d_prev_pilots[0] = current_symbol[11];
            d_prev_pilots[1] = -current_symbol[25];
            d_prev_pilots[2] = current_symbol[39];
            d_prev_pilots[3] = current_symbol[53];
        } else {
            d_prev_pilots[0] = current_symbol[11] * polarity;
            d_prev_pilots[1] = current_symbol[25] * polarity;
            d_prev_pilots[2] = current_symbol[39] * polarity;
            d_prev_pilots[3] = current_symbol[53] * -polarity;
        }

        // remove common phase error
        for (int k = 0; k < 64; k++) {
            current_symbol[k] *= exp(gr_complex(0, -beta));
        }

        if (d_current_symbol >= 2) {
            const double alpha = 0.1;
            d_er = (1 - alpha) * d_er + alpha * er;
        }

        // IMPORTANT: Avoid writing into 'out' for the SIGNAL symbol (index 2).
        // Use a temporary buffer so we don't produce data the scheduler doesn't know about.
        uint8_t* out_bits_ptr = (d_current_symbol == 2) ? sig_bits : (out + o * 48);

        d_equalizer->equalize(
            current_symbol, d_current_symbol, carriers, out_bits_ptr, d_frame_mod);

        if (d_current_symbol == 2) {
            // Decode SIGNAL from the temporary buffer
            if (decode_signal_field(sig_bits)) {
                // Publish tags aligned with the *first data symbol* (o)
                publish_physec_tags(o, beta);
            } else if (d_debug) {
                std::cout << "[physec_eq] SIGNAL decode failed at symbol index "
                          << d_current_symbol << std::endl;
            }
        }

        if (d_current_symbol > 2) {
            // Produce one data symbol (48 bits) and publish soft carriers
            o++;
            message_port_pub(
                pmt::mp("symbols"),
                pmt::cons(pmt::make_dict(), pmt::init_c32vector(48, carriers)));
        }

        i++;
        d_current_symbol++;
    }

    consume(0, i);
    return o;
}

bool physec_frame_equalizer_impl::decode_signal_field(uint8_t* rx_bits)
{
    static ofdm_param ofdm(BPSK_1_2);
    static frame_param frame(ofdm, 0);

    deinterleave(rx_bits);
    uint8_t* decoded_bits = d_decoder.decode(&ofdm, &frame, d_deinterleaved);
    return parse_signal(decoded_bits);
}

void physec_frame_equalizer_impl::deinterleave(uint8_t* rx_bits)
{
    for (int i = 0; i < 48; i++) {
        d_deinterleaved[i] = rx_bits[interleaver_pattern[i]];
    }
}

bool physec_frame_equalizer_impl::parse_signal(uint8_t* decoded_bits)
{
    // -------------------------------------------------------------------------
    // DEBUG: Force PHYSEC encoding and a fixed frame length, bypassing SIGNAL.
    // No header/interface changes; keeps downstream behavior identical.
    // -------------------------------------------------------------------------
    if (DEBUG_FORCE_PHYSEC) { // <<< DEBUG block
        Encoding selected_encoding = Encoding::PHYSEC_QAM16_1_32;
        int forced_psdu_len = physec::clamp_psdu_length(physec::PHYSEC_DEBUG_PSDU_LEN);
        if (forced_psdu_len <= 0) {
            forced_psdu_len = 1;
        }
        if (forced_psdu_len != physec::PHYSEC_DEBUG_PSDU_LEN && d_debug) {
            dout << "PHYSEC equalizer: constrained debug PSDU length "
                 << physec::PHYSEC_DEBUG_PSDU_LEN << " to MAX_PSDU_SIZE="
                 << MAX_PSDU_SIZE << std::endl;
        }

        // Set forced PSDU length (bytes) and remember it for potential recovery paths
        d_frame_bytes         = forced_psdu_len;   // <<< DEBUG
        d_frame_encoding      = static_cast<int>(selected_encoding);
        d_last_frame_bytes    = d_frame_bytes;
        d_last_frame_valid    = true;
        d_last_frame_encoding = selected_encoding;

        // Choose constellation and compute correct number of OFDM data symbols
        d_frame_mod = d_16qam;
        auto layout = physec::compute_layout(d_frame_bytes);               // <<< DEBUG
        d_frame_symbols = layout.n_sym;  // critical for scheduler stop condition

        return true; // Done: we skip normal SIGNAL parsing entirely.
    }

    d_frame_symbols = 0;
    d_frame_encoding = 0;
    bool parity_recovered = false;

    int rate = 0;
    d_frame_bytes = 0;
    bool parity = false;
    for (int i = 0; i < 17; i++) {
        parity ^= decoded_bits[i];
        if (decoded_bits[i] && i < 4) {
            rate |= (1 << i);
        }
        if (decoded_bits[i] && (i > 4) && (i < 17)) {
            d_frame_bytes |= (1 << (i - 5));
        }
    }

    auto dump_signal_bits = [&](const char* /*reason*/) {
        return;
    };

    bool parity_ok = (parity == decoded_bits[17]);
    if (!parity_ok) {
        dout << "PHYSEC equalizer: SIGNAL parity failed -- attempting recovery" << std::endl;
        //dump_signal_bits("parity");
        decoded_bits[17] = parity;
        decoded_bits[4] = 1; // force PHYSEC marker
        parity_ok = true;
        parity_recovered = true;
    }

    const int raw_rate = rate;
    const int known_rates[] = { 6, 8, 9, 10, 11, 12, 13, 14, 15 };
    auto hamming = [](int a, int b) {
        return __builtin_popcount(static_cast<unsigned>(a ^ b) & 0xF);
    };

    int best_rate = raw_rate;
    int best_distance = 5;
    for (int candidate : known_rates) {
        int dist = hamming(raw_rate, candidate);
        if (dist < best_distance) {
            best_distance = dist;
            best_rate = candidate;
        }
    }
    if ((best_rate != raw_rate) && (best_distance <= 2)) {
        rate = best_rate;
    }

    const bool physec_flag_raw = decoded_bits[4];
    bool physec_flag = physec_flag_raw || parity_recovered;

    auto expect_physec = [&]() {
        return parity_recovered || physec_flag_raw ||
               (d_last_frame_valid && d_last_frame_encoding == Encoding::PHYSEC_QAM16_1_32);
    };

    bool treat_physec = (rate == 6) || physec_flag;
    const int dist_to_physec = hamming(raw_rate, 6);
    if (!treat_physec && (dist_to_physec <= 2) && expect_physec()) {
        rate = 6;
        treat_physec = true;
        physec_flag = true;
    }

    Encoding selected_encoding = Encoding::BPSK_1_2;
    if (treat_physec) {
        selected_encoding = Encoding::PHYSEC_QAM16_1_32;
    } else {
        switch (rate) {
        case 11:
            selected_encoding = Encoding::BPSK_1_2;
            break;
        case 15:
            selected_encoding = Encoding::BPSK_3_4;
            break;
        case 10:
            selected_encoding = Encoding::QPSK_1_2;
            break;
        case 14:
            selected_encoding = Encoding::QPSK_3_4;
            break;
        case 9:
            selected_encoding = Encoding::QAM16_1_2;
            break;
        case 13:
            selected_encoding = Encoding::QAM16_3_4;
            break;
        case 8:
            selected_encoding = Encoding::QAM64_2_3;
            break;
        case 12:
            selected_encoding = Encoding::QAM64_3_4;
            break;
        default:
            //dump_signal_bits("unknown");
            dout << "PHYSEC equalizer: unknown encoding (" << rate << ")" << std::endl;
            return false;
        }
        if (d_filter_non_physec) {
            return false;
        }
        //if (d_debug) { dump_signal_bits("non-physec"); }
    }

    bool length_recovered = false;
    const int original_length = d_frame_bytes;
    const int sanitized_length = physec::clamp_psdu_length(original_length);
    if (sanitized_length <= 0) {
        if (d_last_frame_valid) {
            d_frame_bytes = d_last_frame_bytes;
            length_recovered = true;
        } else {
            return false;
        }
    } else {
        if (sanitized_length != original_length) {
            length_recovered = true;
            if (d_debug) {
                dout << "PHYSEC equalizer: truncated PSDU length " << original_length
                     << " to MAX_PSDU_SIZE=" << MAX_PSDU_SIZE << std::endl;
            }
        }
        d_frame_bytes = sanitized_length;
    }

    ofdm_param ofdm(selected_encoding);
    frame_param frame(ofdm, d_frame_bytes);
    d_frame_encoding = static_cast<int>(selected_encoding);

    // Choose constellation + correct symbol count
    switch (selected_encoding) {
    case Encoding::BPSK_1_2:
    case Encoding::BPSK_3_4:
        d_frame_mod = d_bpsk;
        d_frame_symbols = frame.n_sym;
        break;
    case Encoding::QPSK_1_2:
    case Encoding::QPSK_3_4:
        d_frame_mod = d_qpsk;
        d_frame_symbols = frame.n_sym;
        break;
    case Encoding::QAM16_1_2:
    case Encoding::QAM16_3_4:
        d_frame_mod = d_16qam;
        d_frame_symbols = frame.n_sym;
        break;
    case Encoding::PHYSEC_QAM16_1_32: {
        d_frame_mod = d_16qam;
        auto layout = physec::compute_layout(d_frame_bytes);
        d_frame_symbols = layout.n_sym; // <<< critical for PHYSEC frames
        break;
    }
    case Encoding::QAM64_2_3:
    case Encoding::QAM64_3_4:
        d_frame_mod = d_64qam;
        d_frame_symbols = frame.n_sym;
        break;
    }

    d_last_frame_bytes = d_frame_bytes;
    d_last_frame_valid = true;
    d_last_frame_encoding = selected_encoding;
    return true;
}

void physec_frame_equalizer_impl::publish_physec_tags(int output_index, double beta)
{
    pmt::pmt_t dict = pmt::make_dict();
    dict = pmt::dict_add(
        dict, pmt::mp("frame bytes"), pmt::from_uint64(static_cast<uint64_t>(d_frame_bytes)));
    dict = pmt::dict_add(
        dict, pmt::mp("encoding"), pmt::from_uint64(static_cast<uint64_t>(d_frame_encoding)));

    // IMPORTANT: packet_len should reflect ONLY the number of data symbols forwarded by this block.
    // Do NOT add header/LTF/SIGNAL, since those are not emitted downstream.
    const long packet_len = static_cast<long>(d_frame_symbols) * DATA_CARRIERS;
    dict = pmt::dict_add(dict, pmt::mp("packet_len"), pmt::from_long(packet_len));

    dict = pmt::dict_add(
        dict, pmt::mp("psdu_len"), pmt::from_uint64(static_cast<uint64_t>(d_frame_bytes)));
    dict = pmt::dict_add(
        dict, pmt::mp("snr"), pmt::from_double(d_equalizer->get_snr()));
    dict = pmt::dict_add(
        dict, pmt::mp("nominal frequency"), pmt::from_double(d_freq));
    dict = pmt::dict_add(dict,
                         pmt::mp("frequency offset"),
                         pmt::from_double(d_freq_offset_from_synclong));
    dict = pmt::dict_add(dict, pmt::mp("beta"), pmt::from_double(beta));

    std::vector<gr_complex> csi = d_equalizer->get_csi();
    dict = pmt::dict_add(dict, pmt::mp("csi"), pmt::init_c32vector(csi.size(), csi));

    pmt::pmt_t pairs = pmt::dict_items(dict);
    for (int n = 0; n < pmt::length(pairs); n++) {
        pmt::pmt_t pair = pmt::nth(n, pairs);
        add_item_tag(0, nitems_written(0) + output_index, pmt::car(pair), pmt::cdr(pair), alias_pmt());
    }
}

const int physec_frame_equalizer_impl::interleaver_pattern[48] = {
    0, 3, 6, 9, 12, 15, 18, 21, 24, 27, 30, 33, 36, 39, 42, 45,
    1, 4, 7, 10, 13, 16, 19, 22, 25, 28, 31, 34, 37, 40, 43, 46,
    2, 5, 8, 11, 14, 17, 20, 23, 26, 29, 32, 35, 38, 41, 44, 47};

} // namespace ieee802_11
} // namespace gr
