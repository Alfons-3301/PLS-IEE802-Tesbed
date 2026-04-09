/*
 * SPDX-License-Identifier: GPL-3.0-or-later
 */
#ifndef INCLUDED_IEEE802_11_PHYSEC_MAPPER_H
#define INCLUDED_IEEE802_11_PHYSEC_MAPPER_H

#include <gnuradio/block.h>
#include <ieee802_11/api.h>
#include <memory>

namespace gr {
namespace ieee802_11 {

class IEEE802_11_API physec_mapper : virtual public gr::block
{
public:
    typedef std::shared_ptr<physec_mapper> sptr;

    static sptr make(bool debug = false);
};

} // namespace ieee802_11
} // namespace gr

#endif /* INCLUDED_IEEE802_11_PHYSEC_MAPPER_H */

