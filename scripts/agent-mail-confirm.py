#!/usr/bin/env python3
"""Press OK on an alert in the mail client's private display, if it is the topmost window.

Prints "closed" after pressing. An alert only reports something and has a single
OK button in its lower right corner. Anything else on top stays untouched:
cancelling a password request, for example, turns calendars off.
"""
import ctypes
from ctypes import byref, c_char_p, c_int, c_uint, c_ulong, c_void_p
import os
import sys


class ClassHint(ctypes.Structure):
    _fields_ = [("name", c_char_p), ("kind", c_char_p)]


class Attributes(ctypes.Structure):
    # XWindowAttributes; only the position, size and map_state are used.
    _fields_ = [(name, c_int) for name in ("x", "y", "width", "height", "border", "depth")] + [
        ("visual", c_void_p), ("root", c_ulong)] + [
        (name, c_int) for name in ("kind", "bit_gravity", "win_gravity", "backing_store")] + [
        ("planes", c_ulong), ("pixel", c_ulong), ("save_under", c_int), ("colormap", c_ulong),
        ("map_installed", c_int), ("map_state", c_int), ("all_events", ctypes.c_long),
        ("your_events", ctypes.c_long), ("no_propagate", ctypes.c_long), ("override", c_int), ("screen", c_void_p)]


def main():
    if "/agent-mail/xvfb-run." not in os.environ.get("XAUTHORITY", ""):
        sys.exit("Refusing to click outside the mail client's private display.")
    x11, xtst = ctypes.CDLL("libX11.so.6"), ctypes.CDLL("libXtst.so.6")
    x11.XOpenDisplay.restype = c_void_p
    x11.XDefaultRootWindow.restype = c_ulong
    display = c_void_p(x11.XOpenDisplay(None))
    if not display:
        sys.exit("The private display is not available.")
    # While the server is grabbed, no other window can open or move to the top.
    x11.XGrabServer(display)
    root, parent, children, count = c_ulong(), c_ulong(), ctypes.POINTER(c_ulong)(), c_uint()
    x11.XQueryTree(display, c_ulong(x11.XDefaultRootWindow(display)), byref(root), byref(parent),
                   byref(children), byref(count))
    for index in reversed(range(count.value)):  # Topmost first.
        window, attributes = c_ulong(children[index]), Attributes()
        x11.XGetWindowAttributes(display, window, byref(attributes))
        if attributes.map_state != 2 or attributes.width <= 10:
            continue  # Not visible, or a helper window.
        title, hint = c_char_p(), ClassHint()
        x11.XFetchName(display, window, byref(title))
        x11.XGetClassHint(display, window, byref(hint))
        if title.value == b"Alert" and hint.name == b"Thunderbird":
            x, y = attributes.x + attributes.width - 56, attributes.y + attributes.height - 28
            xtst.XTestFakeMotionEvent(display, -1, x, y, c_ulong(0))
            xtst.XTestFakeButtonEvent(display, 1, 1, c_ulong(0))
            xtst.XTestFakeButtonEvent(display, 1, 0, c_ulong(0))
            print("closed")
        break
    x11.XSync(display, 0)
    x11.XUngrabServer(display)
    x11.XSync(display, 0)


if __name__ == "__main__":
    main()
