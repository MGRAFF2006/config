"""Use the documented alternating-frame IR mode of the laptop's 30c9:00ec camera."""

import ctypes
import errno
import fcntl
import os
from pathlib import Path
import re
import stat
import struct
from contextlib import contextmanager


# linux/uvcvideo.h and linux/videodev2.h, Arch x86-64.
UVCIOC_CTRL_QUERY = 0xC0107521
VIDIOC_QUERYBUF = 0xC0585609
SYS_CHAR = Path("/sys/dev/char")
SET_CUR, GET_CUR, GET_MAX, GET_LEN, GET_INFO, GET_DEF = 1, 0x81, 0x83, 0x85, 0x86, 0x87

# Microsoft UVC extensions §2.2.2.6. One streaming interface (3), 7 flag bytes.
DISABLED = bytes.fromhex("01 03 01 00 00 00 00 00 00")
ALTERNATING = bytes.fromhex("01 03 02 00 00 00 00 00 00")
SUPPORTED = bytes.fromhex("01 03 03 00 00 00 00 00 00")
# Unit 7, MS_CAMERA_CONTROL_XU GUID, control bitmap includes selector 6.
IR_UNIT = bytes.fromhex("1d 24 06 07 dc 95 3f 0f 32 26 4e 4c 92 c9 a0 47 82 f4 3b c8 04 01 02 04 26 01 00 00 00")


def _check_device(fd):
    info = os.fstat(fd)
    if not stat.S_ISCHR(info.st_mode) or os.major(info.st_rdev) != 81 or struct.calcsize("@BBBHP") != 16:
        raise ValueError("Expected a V4L2 camera on a 64-bit system")
    video = SYS_CHAR / f"81:{os.minor(info.st_rdev)}"
    interface = video / "device"
    usb = interface / ".."
    if not ((video / "index").read_text().strip() == "0"
            and (interface / "interface").read_text().strip() == "Integrated IR Camera"
            and (interface / "bInterfaceNumber").read_text().strip() == "02"
            and (usb / "idVendor").read_text().strip() == "30c9"
            and (usb / "idProduct").read_text().strip() == "00ec"
            and IR_UNIT in (usb / "descriptors").read_bytes()):
        raise ValueError("Unrecognized IR camera or extension unit")

    # Other video clients need not honor flock. If capture buffer 0 exists,
    # someone has already allocated the stream. Never free their buffers.
    try:
        fcntl.ioctl(fd, VIDIOC_QUERYBUF, struct.pack("@II80x", 0, 1))
    except OSError as error:
        if error.errno != errno.EINVAL:
            raise
    else:
        raise BlockingIOError(errno.EBUSY, "IR camera is in use")


def _control(fd, request, size=9, data=None):
    payload = ctypes.create_string_buffer(size)
    if data is not None:
        payload.raw = data
    query = struct.pack("@BBBHP", 7, 6, request, size, ctypes.addressof(payload))
    fcntl.ioctl(fd, UVCIOC_CTRL_QUERY, query)
    return payload.raw


@contextmanager
def illumination(device_path):
    """Enter before starting IR capture and close the stream before leaving."""
    device = Path(device_path).resolve(strict=True)
    if not re.fullmatch(r"/dev/video[0-9]+", str(device)):
        raise ValueError("Expected a video device")
    fd = os.open(device, os.O_RDWR | os.O_NONBLOCK | os.O_NOFOLLOW)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        _check_device(fd)
        if (_control(fd, GET_INFO, 1) != b"\x03" or _control(fd, GET_LEN, 2) != b"\x09\x00"
                or _control(fd, GET_MAX) != SUPPORTED or _control(fd, GET_DEF) != DISABLED
                or _control(fd, GET_CUR) != DISABLED):
            raise ValueError("Unexpected IR capabilities or initial mode")
        try:
            _control(fd, SET_CUR, data=ALTERNATING)
            if _control(fd, GET_CUR) != ALTERNATING:
                raise OSError("Camera rejected alternating illumination")
            yield
        finally:
            # Some revisions reset the mode automatically on stream close.
            current = _control(fd, GET_CUR)
            if current == ALTERNATING:
                _control(fd, SET_CUR, data=DISABLED)
                current = _control(fd, GET_CUR)
            if current != DISABLED:
                raise OSError("IR mode did not reset")
    finally:
        os.close(fd)
