#!/usr/bin/env python3
"""Verify IR control requests against fake sysfs and a fake camera, without opening hardware."""

import ctypes
import errno
import os
from pathlib import Path
import stat
import struct
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "system/howdy"))
import ir_control as ir


class Illuminator(unittest.TestCase):
    def setUp(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        node = root / "81:2"
        interface = node / "device"
        interface.mkdir(parents=True)
        self.files = {
            node / "index": b"0", interface / "interface": b"Integrated IR Camera",
            interface / "bInterfaceNumber": b"02", node / "idVendor": b"30c9",
            node / "idProduct": b"00ec", node / "descriptors": ir.IR_UNIT,
        }
        for path, value in self.files.items():
            path.write_bytes(value)
        self.enterContext(patch.object(ir, "SYS_CHAR", root))
        self.enterContext(patch.object(Path, "resolve", return_value=Path("/dev/video2")))
        # Real temporary descriptors exercise flock and release even on failure.
        original_open = os.open
        def fake_open(path, flags):
            self.assertEqual(path, Path("/dev/video2"))
            return original_open(root / "lock", os.O_CREAT | flags, 0o600)

        self.enterContext(patch.object(os, "open", fake_open))
        fake_stat = SimpleNamespace(st_mode=stat.S_IFCHR, st_rdev=os.makedev(81, 2))
        self.enterContext(patch.object(os, "fstat", return_value=fake_stat))
        self.enterContext(patch.object(ir.fcntl, "ioctl", self.ioctl))
        self.state = {ir.GET_INFO: b"\x03", ir.GET_LEN: b"\x09\x00", ir.GET_MAX: ir.SUPPORTED,
                      ir.GET_DEF: ir.DISABLED, ir.GET_CUR: ir.DISABLED}
        self.writes = []
        self.busy = False

    def ioctl(self, fd, op, arg):
        if op == ir.VIDIOC_QUERYBUF:
            self.assertEqual(arg, struct.pack("@II80x", 0, 1))
            if self.busy:
                return arg
            raise OSError(errno.EINVAL, "no buffers")
        self.assertEqual(op, ir.UVCIOC_CTRL_QUERY)
        unit, selector, request, size, ptr = struct.unpack("@BBBHP", arg)
        self.assertEqual((unit, selector), (7, 6))
        if request == ir.SET_CUR:
            self.assertEqual(size, 9)
            self.state[ir.GET_CUR] = ctypes.string_at(ptr, size)
            self.writes.append(self.state[ir.GET_CUR])
        else:
            self.assertEqual(size, len(self.state[request]))
            ctypes.memmove(ptr, self.state[request], size)

    def test_control_lifetime(self):
        with self.assertRaisesRegex(RuntimeError, "capture failed"):
            with ir.illumination("ir"):
                self.assertEqual(self.state[ir.GET_CUR], ir.ALTERNATING)
                with self.assertRaises(BlockingIOError):
                    with ir.illumination("ir"):
                        self.fail("overlapping capture")
                raise RuntimeError("capture failed")
        self.assertEqual(self.writes, [ir.ALTERNATING, ir.DISABLED])
        with ir.illumination("ir"):
            self.state[ir.GET_CUR] = ir.DISABLED  # firmware reset on stream close
        self.assertEqual(self.writes, [ir.ALTERNATING, ir.DISABLED, ir.ALTERNATING])

    def test_write_error_restores_mode_if_changed(self):
        def error_after_write(fd, op, arg):
            self.ioctl(fd, op, arg)
            if op == ir.UVCIOC_CTRL_QUERY and arg[2] == ir.SET_CUR and self.state[ir.GET_CUR] == ir.ALTERNATING:
                raise OSError("write interrupted")

        with patch.object(ir.fcntl, "ioctl", error_after_write):
            with self.assertRaisesRegex(OSError, "write interrupted"), ir.illumination("ir"):
                self.fail("uncertain activation")
        self.assertEqual(self.writes, [ir.ALTERNATING, ir.DISABLED])

    def test_reject_ignored_write(self):
        def ignore_writes(fd, op, arg):
            if op != ir.UVCIOC_CTRL_QUERY or arg[2] != ir.SET_CUR:
                self.ioctl(fd, op, arg)

        with patch.object(ir.fcntl, "ioctl", ignore_writes):
            with self.assertRaisesRegex(OSError, "rejected"), ir.illumination("ir"):
                self.fail("activation was not confirmed")

    def test_refuse_unrecognized_or_busy_device(self):
        for path, initial in self.files.items():
            path.write_bytes(b"other")
            with self.assertRaises(ValueError), ir.illumination("ir"):
                self.fail("unexpected camera")
            path.write_bytes(initial)
        self.busy = True
        with self.assertRaises(BlockingIOError), ir.illumination("ir"):
            self.fail("active stream")
        self.assertEqual(self.writes, [])

    def test_refuse_unexpected_controls_without_writing(self):
        for key, value in list(self.state.items()):
            self.state[key] = ir.ALTERNATING if key == ir.GET_CUR else bytes(len(value))
            with self.assertRaises(ValueError), ir.illumination("ir"):
                self.fail("unexpected control value")
            self.state[key] = value
        self.assertEqual(self.writes, [])


if __name__ == "__main__":
    unittest.main()
