# Compatibility shim for CMake >= 4 where the legacy FindPythonInterp module
# is no longer shipped. GNU Radio 3.10 still calls find_package(PythonInterp).

if(DEFINED PYTHONINTERP_FOUND)
    set(PythonInterp_FOUND ${PYTHONINTERP_FOUND})
    return()
endif()

if(PythonInterp_FIND_VERSION)
    if(PythonInterp_FIND_VERSION_EXACT)
        find_package(Python3 ${PythonInterp_FIND_VERSION} EXACT COMPONENTS Interpreter REQUIRED)
    else()
        find_package(Python3 ${PythonInterp_FIND_VERSION} COMPONENTS Interpreter REQUIRED)
    endif()
else()
    find_package(Python3 COMPONENTS Interpreter REQUIRED)
endif()

set(PYTHON_EXECUTABLE "${Python3_EXECUTABLE}")
set(PYTHON_VERSION_STRING "${Python3_VERSION}")
set(PYTHON_VERSION_MAJOR "${Python3_VERSION_MAJOR}")
set(PYTHON_VERSION_MINOR "${Python3_VERSION_MINOR}")
set(PYTHON_VERSION_PATCH "${Python3_VERSION_PATCH}")

set(PYTHONINTERP_FOUND TRUE)
set(PythonInterp_FOUND TRUE)

mark_as_advanced(PYTHON_EXECUTABLE)
