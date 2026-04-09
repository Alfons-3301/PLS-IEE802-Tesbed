/*
 * SPDX-License-Identifier: GPL-3.0-or-later
 */

/***********************************************************************************/
/* This file is manually maintained.                                               */
/***********************************************************************************/

#include <pybind11/pybind11.h>
#include <pybind11/stl.h>

namespace py = pybind11;

#include <ieee802_11/physec_mac.h>
#include <physec_mac_pydoc.h>

void bind_physec_mac(py::module& m)
{
    using physec_mac = ::gr::ieee802_11::physec_mac;

    py::class_<physec_mac, gr::block, gr::basic_block, std::shared_ptr<physec_mac>>(
        m, "physec_mac", D(physec_mac))
        .def(py::init(&physec_mac::make),
             py::arg("src_mac"),
             py::arg("dst_mac"),
             py::arg("bss_mac"),
             D(physec_mac, make));
}

