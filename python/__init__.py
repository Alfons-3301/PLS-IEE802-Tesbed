#
# Copyright 2008,2009 Free Software Foundation, Inc.
#
# SPDX-License-Identifier: GPL-3.0-or-later
#

# The presence of this file turns this directory into a Python package

'''
This is the GNU Radio IEEE802_11 module. Place your Python package
description here (python/__init__.py).
'''
import os

# import pybind11 generated symbols into the ieee802_11 namespace
try:
    from .ieee802_11_python import *  # noqa: F401,F403
except ModuleNotFoundError:
    try:
        from ieee802_11_python import *  # noqa: F401,F403
    except ModuleNotFoundError:
        pass

# import any pure python here
from .utils import *
from .privacy_amplifier import PrivacyAmplificationPdu
#

# Allow imports via both `ieee802_11` and `gnuradio.ieee802_11`
import sys
sys.modules.setdefault("gnuradio.ieee802_11", sys.modules[__name__])

try:
    import gnuradio
except ModuleNotFoundError:
    gnuradio = None

if gnuradio is not None:
    setattr(gnuradio, "ieee802_11", sys.modules[__name__])

del sys
