/* -*- c++ -*- */
/*
 * SPDX-License-Identifier: GPL-3.0-or-later
 */

#pragma once

#include "equalizer/base.h"
#include "viterbi_decoder/viterbi_decoder.h"
#include <ieee802_11/constellations.h>
#include <ieee802_11/physec_frame_equalizer.h>

namespace gr {
namespace ieee802_11 {

class physec_frame_equalizer_impl : public physec_frame_equalizer
{
public:
    physec_frame_equalizer_impl(Equalizer algo,
                                double freq,
                                double bw,
                                bool log,
                                bool debug,
                                bool filter_non_physec);
    ~physec_frame_equalizer_impl() override;

    void set_algorithm(Equalizer algo) override;
    void set_bandwidth(double bw) override;
    void set_frequency(double freq) override;

    void forecast(int noutput_items, gr_vector_int& ninput_items_required) override;
    int general_work(int noutput_items,
                     gr_vector_int& ninput_items,
                     gr_vector_const_void_star& input_items,
                     gr_vector_void_star& output_items) override;

private:
    bool decode_signal_field(uint8_t* rx_bits);
    bool parse_signal(uint8_t* decoded_bits);
    void deinterleave(uint8_t* rx_bits);
    void publish_physec_tags(int output_index, double beta);

    equalizer::base* d_equalizer;
    gr::thread::mutex d_mutex;
    std::vector<gr::tag_t> d_tags;
    bool d_debug;
    bool d_log;
    int d_current_symbol;
    bool d_filter_non_physec;
    viterbi_decoder d_decoder;

    double d_freq;
    double d_freq_offset_from_synclong;
    double d_bw;
    double d_er;
    double d_epsilon0;
    gr_complex d_prev_pilots[4];

    int d_frame_bytes;
    int d_frame_symbols;
    int d_frame_encoding;
    int d_last_frame_bytes;
    bool d_last_frame_valid;
    Encoding d_last_frame_encoding;

    uint8_t d_deinterleaved[48];

    std::shared_ptr<gr::digital::constellation> d_frame_mod;
    constellation_bpsk::sptr d_bpsk;
    constellation_qpsk::sptr d_qpsk;
    constellation_16qam::sptr d_16qam;
    constellation_64qam::sptr d_64qam;

    static const int interleaver_pattern[48];
    static constexpr int HEADER_SYMBOLS = 1;
    static constexpr int DATA_CARRIERS = 48;
};

} // namespace ieee802_11
} // namespace gr
