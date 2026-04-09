/*
 * SPDX-License-Identifier: GPL-3.0-or-later
 */
#ifndef INCLUDED_IEEE802_11_PHYSEC_DECODE_MAC_H
#define INCLUDED_IEEE802_11_PHYSEC_DECODE_MAC_H

#include <gnuradio/block.h>
#include <ieee802_11/api.h>

namespace gr {
namespace ieee802_11 {

class IEEE802_11_API physec_decode_mac : virtual public block
{
public:
    typedef std::shared_ptr<physec_decode_mac> sptr;
    static sptr make(bool log = false, bool debug = false, bool drop_bad_crc = true);
};

} // namespace ieee802_11
} // namespace gr

#endif /* INCLUDED_IEEE802_11_PHYSEC_DECODE_MAC_H */
