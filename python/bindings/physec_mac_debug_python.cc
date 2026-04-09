/*
 * SPDX-License-Identifier: GPL-3.0-or-later
 */

/***********************************************************************************/
/* This file is manually maintained.                                               */
/***********************************************************************************/

#include <pybind11/pybind11.h>
#include <pybind11/stl.h>

namespace py = pybind11;

#include <ieee802_11/physec_mac_debug.h>
#include <physec_mac_debug_pydoc.h>

void bind_physec_mac_debug(py::module& m)
{
    using physec_mac_debug = ::gr::ieee802_11::physec_mac_debug;

    py::class_<physec_mac_debug,
               gr::block,
               gr::basic_block,
               std::shared_ptr<physec_mac_debug>>(m, "physec_mac_debug", D(physec_mac_debug))
        .def(py::init(&physec_mac_debug::make),
             py::arg("src_mac"),
             py::arg("dst_mac"),
             py::arg("bss_mac"),
             D(physec_mac_debug, make))
        .def("reset_sequence_counter",
             &physec_mac_debug::reset_sequence_counter,
             D(physec_mac_debug, reset_sequence_counter));
}

