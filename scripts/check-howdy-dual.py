#!/usr/bin/env python3
"""Check dual-camera policy and process cleanup without a camera, PAM or face data."""

import configparser
from contextlib import contextmanager
import os
import signal
from pathlib import Path
import subprocess
import sys
import tempfile
import time
from unittest.mock import patch

HOWDY = Path(__file__).resolve().parents[1] / "system/howdy"
sys.path.insert(0, str(HOWDY))
import dual_camera


def check_profiles():
    for camera, section, cutoff in (("rgb", "video", 60), ("ir", "infrared", 85)):
        config = configparser.ConfigParser()
        config.read(HOWDY / "config.ini")
        expected = dict(config["video"])
        expected["device_path"] = config[section]["device_path"]
        expected["dark_threshold"] = str(cutoff)
        assert config["video"]["device_path"] != config["infrared"]["device_path"]
        # A camera override must never change how strictly faces are compared.
        config["infrared"]["certainty"] = "9"
        config["infrared"]["timeout"] = "99"
        dual_camera.configure(config, camera)
        assert dict(config["video"]) == expected, camera
        assert config.getfloat("video", "certainty") == 3.5
        assert config.getint("video", "timeout") == 4
        for label in ("IR room", "IR 2", "IRish", "Initial model", ""):
            expected_camera = "ir" if label.startswith("IR ") else "rgb"
            assert dual_camera.model_for_camera({"label": label}, camera) == (expected_camera == camera)
    print("PASS: RGB and infrared use separate profiles and model labels with shared match settings")


# The start barrier proves both workers run concurrently. A stuck worker
# ignores SIGTERM to exercise bounded cleanup after a match or cancellation.
WORKER = """
import os, signal, sys, time
from pathlib import Path
own, peer, result = sys.argv[1:]
signal.alarm(8)  # Bound even the fake worker if the test supervisor fails.
if result == "hang":
    signal.signal(signal.SIGTERM, signal.SIG_IGN)
marker = Path(own + ".new")
marker.write_text(str(os.getpid()))
marker.rename(own)
while not Path(peer).exists():
    time.sleep(0.005)
if result == "hang":
    while Path(own).exists():
        time.sleep(0.01)
elif result == "crash":
    os.kill(os.getpid(), signal.SIGKILL)
elif result == "match":
    time.sleep(0.05)
    sys.exit(42)
else:
    sys.exit(int(result))
"""


def supervise(directory, rgb, ir, action):
    root = Path(directory)
    commands = {
        camera: [sys.executable, "-I", "-c", WORKER, str(root / camera), str(root / peer), result]
        for camera, peer, result in (("rgb", "ir", rgb), ("ir", "rgb", ir))
    }
    parent = os.getpid() if action == "parent-gone" else os.getppid()
    result = dual_camera.race(commands, 1 if action == "timeout" else 10,
                              parent_pid=parent)
    (root / "result").write_text(str(result))
    return result


def check_race(rgb, ir, *, success=False, action="normal"):
    case = (rgb, ir, action)
    with tempfile.TemporaryDirectory(prefix="howdy-race-") as directory:
        root = Path(directory)
        markers = [root / "rgb", root / "ir"]
        # Bound the entire check independently of the supervisor's own deadline.
        command = [sys.executable, "-I", __file__, directory, rgb, ir, action]
        with subprocess.Popen(command) as supervisor:
            try:
                if action == "cancel":
                    deadline = time.monotonic() + 3
                    while not all(marker.exists() for marker in markers):
                        assert supervisor.poll() is None and time.monotonic() < deadline, case
                        time.sleep(0.01)
                    supervisor.terminate()
                status = supervisor.wait(timeout=4)
                assert (status == 0) == success, (case, status)
                if action != "cancel":
                    assert (root / "result").read_text() == str(status), case
                for marker in markers:
                    if action == "parent-gone" and not marker.exists():
                        continue
                    pid = int(marker.read_text())
                    assert not Path(f"/proc/{pid}").exists(), (case, "worker not reaped", pid)
            finally:
                if supervisor.poll() is None:
                    supervisor.kill()


def fake_matcher(root, camera):
    """Run the production camera-opening code with a fake light and stream."""
    signal.alarm(8)
    config = configparser.ConfigParser()
    config.read(root / "test.ini")
    dual_camera.configure(config, camera)
    case = root.name

    def record(event):
        with (root / "events").open("a") as out:
            print(event, file=out)

    @contextmanager
    def lamp(device):
        assert camera == "ir" and device == "/fake/ir"
        if case in ("stall", "busy"):
            (root / "ready").touch()
            if case == "stall":
                time.sleep(6)
            raise BlockingIOError
        record("on")
        try:
            yield
        finally:
            record("off")

    class Capture:
        def __init__(self, settings):
            assert settings["video"]["device_path"] == "/fake/" + camera
            if camera == "ir":
                record("open")

        def release(self):
            if camera == "ir":
                record("release")

    with patch("ir_control.illumination", lamp):
        dual_camera.open_camera(config, camera, Capture)
        if camera == "ir":
            if case == "ir-match":
                return dual_camera.MATCH
            (root / "ready").touch()
            signal.pause()  # A winning RGB worker should trigger SIGTERM.
            return dual_camera.ABORT
        if case == "ir-match":
            return dual_camera.TIMEOUT
        if case != "rgb-only":
            while not (root / "ready").exists():
                time.sleep(0.01)
        return dual_camera.MATCH


def check_authenticate():
    with tempfile.TemporaryDirectory(prefix="howdy-commands-") as directory:
        for case in ("ir-match", "rgb-match", "stall", "busy", "rgb-only"):
            root = Path(directory) / case
            root.mkdir()
            config = root / "test.ini"
            rgb = "[video]\ntimeout = 4\ndevice_path = /fake/rgb\ndark_threshold = 60\n"
            ir = "[infrared]\ndevice_path = /fake/ir\ndark_threshold = 85\n"
            config.write_text(rgb if case == "rgb-only" else rgb + ir)
            start = time.monotonic()
            # Pass the fixture directory as a synthetic username to both workers.
            assert dual_camera.authenticate(__file__, str(root), config) == 0, case
            assert time.monotonic() - start < 4, ("RGB waited on IR setup", case)
            if case in ("ir-match", "rgb-match"):
                assert (root / "events").read_text().splitlines() == ["on", "open", "release", "off"], case
            else:
                assert not (root / "events").exists(), case
    print("PASS: IR releases before reset on match or SIGTERM, stalled or busy IR leaves RGB available")


def main():
    check_profiles()
    check_authenticate()
    check_race("match", "hang", success=True)
    check_race("hang", "match", success=True)
    check_race("14", "match", success=True)
    check_race("match", "13", success=True)
    check_race("11", "13")
    check_race("crash", "0")
    check_race("0", "0")
    check_race("hang", "hang", action="timeout")
    check_race("hang", "hang", action="cancel")
    check_race("match", "match", action="parent-gone")
    print("PASS: either worker can match, failure and cancellation deny access, all workers reaped")


if __name__ == "__main__":
    if len(sys.argv) == 3:
        sys.exit(fake_matcher(Path(sys.argv[1]), sys.argv[2]))
    if len(sys.argv) > 1:
        sys.exit(supervise(*sys.argv[1:]))
    main()
