# Compatibility shim for CMake >= 4 where the legacy FindPythonLibs module
# is no longer shipped. GNU Radio 3.10 still calls find_package(PythonLibs).

if(DEFINED PYTHONLIBS_FOUND)
    set(PythonLibs_FOUND ${PYTHONLIBS_FOUND})
    return()
endif()

if(PythonLibs_FIND_VERSION)
    if(PythonLibs_FIND_VERSION_EXACT)
        find_package(Python3 ${PythonLibs_FIND_VERSION} EXACT COMPONENTS Development REQUIRED)
    else()
        find_package(Python3 ${PythonLibs_FIND_VERSION} COMPONENTS Development REQUIRED)
    endif()
else()
    find_package(Python3 COMPONENTS Development REQUIRED)
endif()

set(PYTHON_LIBRARIES "${Python3_LIBRARIES}")
if(Python3_LIBRARY)
    set(PYTHON_LIBRARY "${Python3_LIBRARY}")
else()
    list(GET PYTHON_LIBRARIES 0 PYTHON_LIBRARY)
endif()

set(PYTHON_INCLUDE_DIRS "${Python3_INCLUDE_DIRS}")
set(PYTHON_INCLUDE_PATH "${Python3_INCLUDE_DIRS}")
set(PYTHONLIBS_VERSION_STRING "${Python3_VERSION}")
set(PYTHON_LIBRARY_RELEASE "${PYTHON_LIBRARY}")

set(PYTHONLIBS_FOUND TRUE)
set(PythonLibs_FOUND TRUE)

mark_as_advanced(
    PYTHON_LIBRARIES
    PYTHON_LIBRARY
    PYTHON_INCLUDE_DIRS
    PYTHON_INCLUDE_PATH
    PYTHONLIBS_VERSION_STRING
)
