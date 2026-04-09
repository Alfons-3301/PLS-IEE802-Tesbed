/*
 * SPDX-License-Identifier: GPL-3.0-or-later
 */

/***********************************************************************************/
/* This file is manually maintained.                                               */
/***********************************************************************************/

#include <pybind11/pybind11.h>

namespace py = pybind11;

#include <ieee802_11/physec_mapper.h>
#include <physec_mapper_pydoc.h>

void bind_physec_mapper(py::module& m)
{
    using physec_mapper = ::gr::ieee802_11::physec_mapper;

    py::class_<physec_mapper, gr::block, gr::basic_block, std::shared_ptr<physec_mapper>>(
        m, "physec_mapper", D(physec_mapper))
        .def(py::init(&physec_mapper::make),
             py::arg("debug") = false,
             D(physec_mapper, make));
}

