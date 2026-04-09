/*
 * SPDX-License-Identifier: GPL-3.0-or-later
 */
#ifndef INCLUDED_IEEE802_11_PHYSEC_MAC_DEBUG_H
#define INCLUDED_IEEE802_11_PHYSEC_MAC_DEBUG_H

#include <gnuradio/block.h>
#include <ieee802_11/api.h>
#include <memory>
#include <vector>

namespace gr {
namespace ieee802_11 {

class IEEE802_11_API physec_mac_debug : virtual public gr::block
{
public:
    typedef std::shared_ptr<physec_mac_debug> sptr;

    static sptr make(std::vector<uint8_t> src_mac,
                     std::vector<uint8_t> dst_mac,
                     std::vector<uint8_t> bss_mac);

    virtual void reset_sequence_counter() = 0;
};

} // namespace ieee802_11
} // namespace gr

#endif /* INCLUDED_IEEE802_11_PHYSEC_MAC_DEBUG_H */

