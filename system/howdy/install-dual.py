#!/usr/bin/env python3
"""Install or restore the laptop's two-camera Howdy adapter without editing PAM."""

import argparse
import hashlib
import os
from pathlib import Path
import stat
import subprocess
import tempfile

SOURCE = Path(__file__).resolve().parent
LIB = Path("/usr/local/lib/howdy-dual")
HOOK = Path("/etc/pacman.d/hooks/95-howdy-dual.hook")
CONFIG = Path("/etc/howdy/config.ini")
COMPARE = Path("/usr/lib/howdy/compare.py")
# howdy-git r668.15329d6-1. Never guess where to insert authentication code.
STOCK = "b518ea3b1cc65c834e75a4ec0ad37e8ac5d2c284896b504e8b542eac8871d9c2"
DUAL = "00e94e430f3c533d17934caf788b3db2f62a6aec92915a8e3c8290858ef6a571"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def write(path, data, mode=0o644):
    path.parent.mkdir(mode=0o755, parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        tmp.write(data)
        tmp.flush()
        os.fchmod(tmp.fileno(), mode)
        os.fsync(tmp.fileno())
    try:
        os.replace(tmp.name, path)
    finally:
        Path(tmp.name).unlink(missing_ok=True)


def patched(original, reverse=False):
    option = "-R" if reverse else "--forward"
    result = subprocess.run(["/usr/bin/patch", "--batch", "--silent", "--fuzz=0", option,
                             "-o", "-", str(original)], input=(SOURCE / "dual-camera.patch").read_bytes(),
                            stdout=subprocess.PIPE, check=True)
    if digest(result.stdout) != (STOCK if reverse else DUAL):
        raise SystemExit("Unexpected Howdy patch result. Leaving the matcher untouched.")
    compile(result.stdout, str(original), "exec")
    return result.stdout


def install_config():
    # Keep unrelated local settings and all biometric enrollments intact.
    current = CONFIG.read_bytes()
    managed = (SOURCE / "config.ini").read_bytes()
    if current == managed:
        return
    # Only migrate the known laptop config. Do not overwrite another camera or policy.
    if digest(current) != "d300d27fbb339b44b4a9a4b4c5487b42facfd399c946e4a2b94a86ede61e5a42":
        raise SystemExit("Unexpected local Howdy settings. Review and apply the camera profile separately.")
    write(CONFIG, managed, CONFIG.stat().st_mode & 0o777)


def check_path(path, *, directory=False):
    mode = path.lstat()
    correct_type = stat.S_ISDIR(mode.st_mode) if directory else stat.S_ISREG(mode.st_mode)
    if not correct_type or mode.st_uid != 0 or mode.st_mode & 0o022:
        raise SystemExit(f"Unsafe owner, type or permissions: {path}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--apply", action="store_true")
    mode.add_argument("--restore", action="store_true")
    mode.add_argument("--refresh", action="store_true")
    args = parser.parse_args()
    if os.geteuid() != 0:
        parser.error("System installation requires root")
    if COMPARE.is_symlink() or CONFIG.is_symlink():
        parser.error("Expected regular Howdy files")
    current = digest(COMPARE.read_bytes())
    if args.restore:
        if current == DUAL:
            write(COMPARE, patched(COMPARE, reverse=True), 0o444)
        if HOOK.exists() and HOOK.read_bytes() == (LIB / HOOK.name).read_bytes():
            HOOK.unlink()
        print("Dual capture disabled. The stock matcher ignores the infrared section.")
        return
    if current not in (STOCK, DUAL):
        parser.error("Unreviewed Howdy version. Keeping the packaged matcher without dual capture.")
    target = patched(COMPARE) if current == STOCK else None
    files = ("dual_camera.py", "ir_control.py", "dual-camera.patch", "install-dual.py", HOOK.name)
    if args.apply:
        check_path(LIB.parent, directory=True)
        LIB.mkdir(mode=0o755, exist_ok=True)
    check_path(LIB, directory=True)
    if args.apply:
        contents = {name: (SOURCE / name).read_bytes() for name in files}
        for name, data in contents.items():
            if name.endswith(".py"):
                compile(data, name, "exec")
        HOOK.parent.mkdir(mode=0o755, exist_ok=True)
        check_path(HOOK.parent, directory=True)
        if HOOK.is_symlink() or (HOOK.exists() and HOOK.read_bytes() != contents[HOOK.name]):
            parser.error("Refusing to overwrite an unrelated package hook.")
        install_config()
        for name, data in contents.items():
            write(LIB / name, data)
    for name in files:
        check_path(LIB / name)
    if args.apply:
        write(HOOK, contents[HOOK.name])
    if target is not None:
        if digest(COMPARE.read_bytes()) != STOCK:
            parser.error("Howdy changed while staging")
        write(COMPARE, target, 0o444)
    print("Dual-camera matcher installed. Existing PAM stacks are unchanged.")


if __name__ == "__main__":
    main()
