/*
 * SPDX-License-Identifier: GPL-3.0-or-later
 */

/***********************************************************************************/
/* This file is manually maintained.                                               */
/***********************************************************************************/

#include <pybind11/pybind11.h>

namespace py = pybind11;

#include <ieee802_11/physec_decode_mac.h>
#include <physec_decode_mac_pydoc.h>

void bind_physec_decode_mac(py::module& m)
{
    using physec_decode_mac = ::gr::ieee802_11::physec_decode_mac;

    py::class_<physec_decode_mac,
               gr::block,
               gr::basic_block,
               std::shared_ptr<physec_decode_mac>>(m, "physec_decode_mac", D(physec_decode_mac))
        .def(py::init(&physec_decode_mac::make),
             py::arg("log") = false,
             py::arg("debug") = false,
             py::arg("drop_bad_crc") = true,
             D(physec_decode_mac, make));
}
