/*
 * SPDX-License-Identifier: GPL-3.0-or-later
 */

/***********************************************************************************/
/* This file is manually maintained.                                               */
/***********************************************************************************/

#include <pybind11/pybind11.h>

namespace py = pybind11;

#include <ieee802_11/physec_length_tag_rewriter.h>
void bind_physec_length_tag_rewriter(py::module& m)
{
    using physec_length_tag_rewriter = ::gr::ieee802_11::physec_length_tag_rewriter;

    py::class_<physec_length_tag_rewriter,
               gr::sync_block,
               gr::block,
               gr::basic_block,
               std::shared_ptr<physec_length_tag_rewriter>>(m,
                                                            "physec_length_tag_rewriter",
                                                            "Rewrites packet length tags for PHYSEC bursts.")
        .def(py::init(&physec_length_tag_rewriter::make),
             py::arg("debug") = false,
             "Construct the tag rewriter block.");
}
