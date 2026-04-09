/*
 * SPDX-License-Identifier: GPL-3.0-or-later
 */

/***********************************************************************************/
/* This file is manually maintained.                                               */
/***********************************************************************************/

#include <pybind11/pybind11.h>

namespace py = pybind11;

#include <ieee802_11/physec_frame_equalizer.h>

void bind_physec_frame_equalizer(py::module& m)
{
    using physec_frame_equalizer = ::gr::ieee802_11::physec_frame_equalizer;

    py::class_<physec_frame_equalizer,
               gr::block,
               gr::basic_block,
               std::shared_ptr<physec_frame_equalizer>>(m,
                                                        "physec_frame_equalizer",
                                                        "PHYSEC aware WiFi frame equalizer.")
        .def(py::init(&physec_frame_equalizer::make),
             py::arg("algo"),
             py::arg("freq"),
             py::arg("bw"),
             py::arg("log"),
             py::arg("debug"),
             py::arg("filter_non_physec") = false,
             "Create a PHYSEC frame equalizer.")
        .def("set_algorithm",
             &physec_frame_equalizer::set_algorithm,
             py::arg("algo"),
             "Switch between equalization algorithms.")
        .def("set_bandwidth",
             &physec_frame_equalizer::set_bandwidth,
             py::arg("bw"),
             "Update channel bandwidth.")
        .def("set_frequency",
             &physec_frame_equalizer::set_frequency,
             py::arg("freq"),
             "Update the nominal RF frequency.");
}
