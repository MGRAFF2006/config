#!/usr/bin/env python3
"""Open windows on a throwaway display and check which one gets the click. Needs xvfb-run."""
import ctypes
from ctypes import byref, c_char_p, c_long, c_ulong, c_void_p
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

SCRIPT = Path(__file__).resolve().with_name("agent-mail-confirm.py")
ALERT = ("Alert", "Thunderbird", 566, 114)
CASES = (  # Windows from bottom to top, and the one that may be clicked.
    ((("Inbox", "Mail", 900, 400), ALERT), "Alert"),
    ((ALERT, ("helper", "thunderbird", 10, 10)), "Alert"),
    ((ALERT, ("Authentication Required", "Thunderbird", 694, 176)), None),
    ((ALERT, ("Reminder", "Calendar", 600, 300)), None),
    ((ALERT, ("Inbox", "Mail", 900, 400)), None),
)


class ClassHint(ctypes.Structure):
    _fields_ = [("name", c_char_p), ("kind", c_char_p)]


def clicked(windows):
    x11 = ctypes.CDLL("libX11.so.6")
    x11.XOpenDisplay.restype = c_void_p
    x11.XDefaultRootWindow.restype = x11.XCreateSimpleWindow.restype = c_ulong
    display, names = c_void_p(x11.XOpenDisplay(None)), {}
    for title, name, width, height in windows:
        root = c_ulong(x11.XDefaultRootWindow(display))
        window = c_ulong(x11.XCreateSimpleWindow(display, root, 437, 397, width, height, 0, c_ulong(0), c_ulong(0)))
        x11.XStoreName(display, window, title.encode())
        x11.XSetClassHint(display, window, byref(ClassHint(name.encode(), b"thunderbird")))
        x11.XSelectInput(display, window, c_long(4))  # Button presses.
        x11.XMapRaised(display, window)
        names[window.value] = title
    x11.XSync(display, 0)
    time.sleep(0.3)
    output = subprocess.run([sys.executable, str(SCRIPT)], check=True, capture_output=True, text=True).stdout.strip()
    time.sleep(0.3)
    event, hits = (c_long * 24)(), []
    while x11.XPending(display):
        x11.XNextEvent(display, byref(event))
        if event[0] & 0xffffffff == 4:
            hits.append(names[event[4]])
    x11.XCloseDisplay(display)
    return output, hits


def main():
    if len(sys.argv) == 1:
        with tempfile.TemporaryDirectory() as directory:
            private = Path(directory, "agent-mail/xvfb-run.test")
            private.mkdir(parents=True)
            subprocess.run(["xvfb-run", "-a", "-f", str(private / "Xauthority"), "-s", "-screen 0 1440x900x24 -nolisten tcp",
                            sys.executable, __file__, "run"], check=True)
        return
    for windows, expected in CASES:
        assert clicked(windows) == (("closed", [expected]) if expected else ("", [])), windows
    refused = subprocess.run([sys.executable, str(SCRIPT)], env={**os.environ, "XAUTHORITY": "/other"}, capture_output=True)
    assert refused.returncode == 1
    print("PASS: only an alert on top is confirmed")


if __name__ == "__main__":
    main()
