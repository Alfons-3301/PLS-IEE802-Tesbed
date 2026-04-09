/* -*- c++ -*- */
/*
 * SPDX-License-Identifier: GPL-3.0-or-later
 */

#pragma once

#include <ieee802_11/physec_length_tag_rewriter.h>

#include <gnuradio/thread/thread.h>

namespace gr {
namespace ieee802_11 {

class physec_length_tag_rewriter_impl : public physec_length_tag_rewriter
{
public:
    explicit physec_length_tag_rewriter_impl(bool debug);
    ~physec_length_tag_rewriter_impl() override = default;

    int work(int noutput_items,
             gr_vector_const_void_star& input_items,
             gr_vector_void_star& output_items) override;

private:
    const bool d_debug;
    pmt::pmt_t d_key_packet_len;
   pmt::pmt_t d_key_psdu_len;
   pmt::pmt_t d_key_encoding;
    static constexpr int HEADER_SYMBOLS = 1;
    static constexpr int DATA_CARRIERS = 48;
};

} // namespace ieee802_11
} // namespace gr
