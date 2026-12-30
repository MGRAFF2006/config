#!/usr/bin/env python3
"""Click once at X Y on the display in DISPLAY. Only for the mail client's private one."""
import ctypes
import os
import sys

x, y = map(int, sys.argv[1:3])
if "/agent-mail/xvfb-run." not in os.environ.get("XAUTHORITY", ""):
    sys.exit("Refusing to click outside the mail client's private display.")
x11 = ctypes.CDLL("libX11.so.6")
xtst = ctypes.CDLL("libXtst.so.6")
x11.XOpenDisplay.restype = ctypes.c_void_p
display = ctypes.c_void_p(x11.XOpenDisplay(None))
if not display:
    sys.exit("The private display is not available.")
xtst.XTestFakeMotionEvent(display, -1, x, y, ctypes.c_ulong(0))
xtst.XTestFakeButtonEvent(display, 1, 1, ctypes.c_ulong(200))
xtst.XTestFakeButtonEvent(display, 1, 0, ctypes.c_ulong(80))
x11.XSync(display, 0)
