/* -*- c++ -*- */
/*
 * Copyright 2024
 *
 * This file is part of GNU Radio
 *
 * SPDX-License-Identifier: GPL-3.0-or-later
 */

#pragma once

#include <gnuradio/sync_block.h>
#include <ieee802_11/api.h>

namespace gr {
namespace ieee802_11 {

/*! \brief Rewrites packet length tags for PHYSEC bursts.
 *
 * This block expects the 802.11 PHYSEC tagged stream (complex scalars) and
 * recomputes the `packet_len` tag based on the PHYSEC layout so that
 * downstream OFDM helper blocks see the correct number of items per burst.
 *
 * All existing tags are forwarded unchanged except `packet_len`, which is
 * replaced with the recalculated value for PHYSEC frames. Frames using any
 * other encoding are passed through untouched.
 */
class IEEE802_11_API physec_length_tag_rewriter : virtual public gr::sync_block
{
public:
    typedef std::shared_ptr<physec_length_tag_rewriter> sptr;

    static sptr make(bool debug = false);
};

} // namespace ieee802_11
} // namespace gr
