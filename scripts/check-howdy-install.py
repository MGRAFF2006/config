#!/usr/bin/env python3
"""Exercise the guarded Howdy installation in a private mount namespace on Arch."""

from pathlib import Path
import shutil
import subprocess
import tempfile

SOURCE = Path(__file__).resolve().parents[1] / "system/howdy"
LIB = Path("/usr/lib/howdy")

# Only temporary directories are writable. No physical devices or real models.
CHECK = """
set -eu
installer=/usr/local/lib/howdy-dual/install-dual.py
matcher=/usr/lib/howdy/compare.py
hook=/etc/pacman.d/hooks/95-howdy-dual.hook
run() { /usr/bin/python3 -I -B "$@"; }
if grep -q 'import dual_camera' "$matcher"; then
    run /tmp/source/install-dual.py --restore
fi
cp "$matcher" /tmp/original
mkdir -m 0777 /usr/local/lib/howdy-dual
if run /tmp/source/install-dual.py --apply 2>/dev/null; then exit 1; fi
test ! -e "$hook"
rmdir /usr/local/lib/howdy-dual
ln -s /tmp /usr/local/lib/howdy-dual
if run /tmp/source/install-dual.py --apply 2>/dev/null; then exit 1; fi
test ! -e "$hook"
unlink /usr/local/lib/howdy-dual
cmp "$matcher" /tmp/original
echo '# other configuration' >> /etc/howdy/config.ini
if run /tmp/source/install-dual.py --apply 2>/dev/null; then exit 1; fi
cmp "$matcher" /tmp/original
cp /tmp/source/config.ini /etc/howdy/config.ini
run /tmp/source/install-dual.py --apply
run /tmp/source/install-dual.py --apply
test -r "$hook"
cp "$matcher" /tmp/patched
# Howdy's own missing-model result must survive the real worker launch.
result=0
run "$matcher" fake-account || result=$?
test "$result" = 10
cp --remove-destination /tmp/original "$matcher"
run "$installer" --refresh
cmp /tmp/patched "$matcher"
chmod u+w "$matcher"
echo '# unreviewed upgrade' >> "$matcher"
cp "$matcher" /tmp/changed
if run "$installer" --refresh 2>/dev/null; then exit 1; fi
cmp /tmp/changed "$matcher"
cp /tmp/patched "$matcher"
run "$installer" --restore
cmp /tmp/original "$matcher"
test ! -e "$hook"
"""


def main():
    with tempfile.TemporaryDirectory(prefix="howdy-install-") as directory:
        root = Path(directory)
        shutil.copytree(LIB, root / "howdy")
        (root / "howdy/compare.py").chmod(0o644)
        (root / "config").mkdir()
        (root / "config/models").mkdir()
        (root / "local").mkdir()
        (root / "pacman").mkdir()
        shutil.copyfile(SOURCE / "config.ini", root / "config/config.ini")
        subprocess.run(["bwrap", "--unshare-user", "--uid", "0", "--gid", "0",
                        "--unshare-pid", "--unshare-net", "--die-with-parent",
                        "--ro-bind", "/", "/", "--dev", "/dev", "--proc", "/proc",
                        "--tmpfs", "/run", "--tmpfs", "/tmp", "--tmpfs", "/home",
                        "--ro-bind", SOURCE, "/tmp/source", "--bind", root / "config", "/etc/howdy",
                        "--bind", root / "howdy", LIB, "--bind", root / "local", "/usr/local/lib",
                        "--bind", root / "pacman", "/etc/pacman.d", "--chdir", "/tmp",
                        "--clearenv", "--setenv", "PATH", "/usr/bin", "sh", "-c", CHECK],
                       check=True, timeout=30)
    print("PASS: install, missing model denial, package refresh, unknown source refusal and restore")


if __name__ == "__main__":
    main()
