/* -*- c++ -*- */
/*
 * SPDX-License-Identifier: GPL-3.0-or-later
 */

#pragma once

#include <ieee802_11/api.h>
#include <ieee802_11/frame_equalizer.h>
#include <gnuradio/block.h>

namespace gr {
namespace ieee802_11 {

/*!
 * \brief Frame equalizer tailored for the PHYSEC pipeline.
 *
 * This block mirrors the behaviour of the legacy ieee802_11 frame equalizer but
 * augments the SIGNAL-field handling so that PHYSEC specific frame metadata
 * (packet_len, psdu_len) is consistent with the custom mapper/decoder.
 */
class IEEE802_11_API physec_frame_equalizer : virtual public gr::block
{
public:
    typedef std::shared_ptr<physec_frame_equalizer> sptr;

    static sptr make(Equalizer algo,
                     double freq,
                     double bw,
                     bool log,
                     bool debug,
                     bool filter_non_physec = false);

    virtual void set_algorithm(Equalizer algo) = 0;
    virtual void set_bandwidth(double bw) = 0;
    virtual void set_frequency(double freq) = 0;
};

} // namespace ieee802_11
} // namespace gr
