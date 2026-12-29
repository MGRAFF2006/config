"""Race two isolated instances of Howdy's own matcher on the laptop."""

import atexit
import configparser
from contextlib import ExitStack
import os
import signal
import subprocess
import sys
import time

# Only the explicit successful match in the reviewed compare.py patch sends this.
# A worker falling off the end of a script (exit 0) must never authorize anyone.
MATCH = 42
TIMEOUT = 11
ABORT = 12
NO_DEVICE = 14


def model_for_camera(model, camera):
    return model["label"].startswith("IR ") == (camera == "ir")


def configure(config, camera):
    if camera == "ir":
        for key in ("device_path", "dark_threshold"):
            config["video"][key] = config["infrared"][key]


def open_camera(config, camera, capture_class):
    """Keep all camera operations in the worker, including illumination setup."""
    if camera == "rgb":
        return capture_class(config)
    import ir_control

    def stop(signum, frame):
        raise SystemExit(ABORT)

    signal.signal(signal.SIGTERM, stop)
    try:
        with ExitStack() as stack:
            stack.enter_context(ir_control.illumination(config["video"]["device_path"]))
            stream = capture_class(config)
            stack.callback(stream.release)
            # Howdy exits via sys.exit. Release the stream before restoring the mode.
            atexit.register(stack.pop_all().close)
            return stream
    except (OSError, ValueError):
        raise SystemExit(NO_DEVICE) from None


def race(commands, timeout, *, parent_pid=None):
    """Stop promptly on success, PAM cancellation, or a stuck camera."""
    cancelled = False

    def cancel(signum, frame):
        nonlocal cancelled
        cancelled = True

    def stopped():
        return cancelled or (parent_pid is not None and os.getppid() != parent_pid)

    deadline = time.monotonic() + timeout
    handlers = {sig: signal.signal(sig, cancel) for sig in (signal.SIGTERM, signal.SIGINT)}
    try:
        result = _compare(commands, deadline, stopped)
        return ABORT if stopped() else result
    finally:
        for sig, previous in handlers.items():
            signal.signal(sig, previous)


def _compare(commands, deadline, stopped):
    workers = {}
    failures = []
    try:
        for camera, command in commands.items():
            if stopped():
                return ABORT
            try:
                workers[camera] = subprocess.Popen(command, stdin=subprocess.DEVNULL,
                                                   start_new_session=True)
            except (OSError, ValueError):
                failures.append(NO_DEVICE)
        while workers:
            if stopped():
                return ABORT
            if time.monotonic() >= deadline:
                return TIMEOUT
            for camera, worker in list(workers.items()):
                code = worker.poll()
                if code is None:
                    continue
                del workers[camera]
                if code == MATCH:
                    return 0
                failures.append(code)
            if workers:
                time.sleep(0.02)
        # Preserve Howdy's failure codes, prioritizing an actual recognition attempt.
        return next((code for code in (TIMEOUT, 13, 10, NO_DEVICE) if code in failures), ABORT)
    finally:
        for worker in workers.values():
            try:
                os.killpg(worker.pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
        for worker in workers.values():
            try:
                worker.wait(timeout=0.25)
            except subprocess.TimeoutExpired:
                worker.kill()
                worker.wait(timeout=0.5)


def authenticate(script, username, config_path):
    parent = os.getppid()
    config = configparser.ConfigParser()
    with open(config_path, encoding="utf-8") as stream:
        config.read_file(stream)
    # Allow up to three seconds for interpreter, camera and detector startup.
    timeout = config.getint("video", "timeout", fallback=4)
    if timeout <= 0 or parent == 1 or config.getboolean("rubberstamps", "enabled", fallback=False):
        return ABORT
    command = [sys.executable, "-I", "-B", script, username]
    commands = {"rgb": command + ["rgb"]}
    try:
        path = config.get("infrared", "device_path")
        threshold = config.getint("infrared", "dark_threshold")
        if path and 0 <= threshold <= 100:
            commands["ir"] = command + ["ir"]
    except (ValueError, configparser.Error):
        pass  # The ordinary RGB-only configuration also works.
    return race(commands, timeout + 3, parent_pid=parent)
