"""Manage the TU session through eduVPN. Only return display data to DMS."""
import fcntl
import json
import os
from pathlib import Path
import subprocess
import sys

URL = "https://eduvpn.tu-dortmund.de/"
TU = "1," + URL
CONFIG = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "eduvpn"
MODES = {"split-tunnel": False, "full": True}


class PanelError(Exception):
    pass


class OtherSession(PanelError):
    pass


def network(*args):
    return subprocess.check_output(
        ["nmcli", "-t", "-f", *args], env=dict(os.environ, LC_ALL="C"),
        text=True, timeout=5, stderr=subprocess.DEVNULL,
    ).splitlines()


def on_eduroam():
    return "yes:eduroam" in network("ACTIVE,SSID", "device", "wifi", "list", "--rescan", "no")


def status():
    # Reading the metadata avoids starting a second client (which saves state on exit).
    state = json.loads((CONFIG / "state.json").read_text())["v2"]
    if state.get("last_chosen_id") != TU:
        raise OtherSession("Select TU Dortmund University in eduVPN first.")
    server = state["server_list"][TU]
    profiles = server["profiles"]
    modes = [name for name, gateway in MODES.items()
             if profiles["map"].get(name, {}).get("default_gateway") is gateway]
    uuid = (CONFIG / "uuid").read_text().strip() if (CONFIG / "uuid").exists() else ""
    protocol = ""
    for line in network("UUID,NAME,TYPE,STATE", "connection", "show", "--active"):
        key, details = line.split(":", 1)
        name, kind, phase = details.rsplit(":", 2)
        if name != "eduVPN" and key != uuid:
            continue
        if key != uuid or name != "eduVPN":
            raise OtherSession("Check the active connection in eduVPN.")
        if phase != "activated":
            raise PanelError("Waiting for eduVPN. Check the app if this continues.")
        protocol = {"wireguard": "WireGuard", "vpn": "OpenVPN"}[kind]
    return dict(connected=bool(protocol), protocol=protocol, profile=profiles.get("current", ""),
                modes=modes, expires=server.get("expire_time", ""), error="")


def require_closed_app():
    # The GUI saves its in-memory profile again on exit. Check before disconnecting.
    owner = subprocess.check_output(
        ["busctl", "--user", "call", "org.freedesktop.DBus", "/org/freedesktop/DBus",
         "org.freedesktop.DBus", "NameHasOwner", "s", "org.eduvpn.client"],
        text=True, timeout=5, stderr=subprocess.DEVNULL,
    )
    if owner.strip() != "b false":
        raise PanelError("Close the eduVPN window before switching profiles here.")


def select_profile(mode):
    # The client library also supports changing the profile while disconnected.
    from eduvpn.variants import EDUVPN
    from eduvpn_common.main import EduVPN

    client = EduVPN(*EDUVPN.settings)
    client.register()
    try:
        if status()["connected"]:
            raise PanelError("The connection changed. Try again.")
        client.set_profile(mode)
    finally:
        client.deregister()


def cli(*args):
    # The CLI can emit a private authorization link and exit zero even on failure.
    subprocess.run(["eduvpn-cli", *args], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                   stderr=subprocess.DEVNULL, timeout=90)


def run(action, mode):
    info = status()
    if action == "status":
        return info
    if action == "auto":
        if not info["connected"] or not on_eduroam():
            return info
        action = "disconnect"
    if action in ("connect", "switch"):
        if mode not in info["modes"]:
            raise PanelError("Select an available profile in eduVPN.")
        if on_eduroam():
            raise PanelError("TU VPN is paused on eduroam.")
        if mode != info["profile"]:
            require_closed_app()
        if action == "connect" and info["connected"]:
            raise PanelError("Already connected. Refresh the menu.")
    if action in ("disconnect", "switch"):
        if not info["connected"]:
            raise PanelError("The tunnel is no longer active.")
        cli("disconnect")
        info = status()
        if info["connected"]:
            raise PanelError("Could not disconnect. Check eduVPN.")
        if action == "disconnect":
            return info
    if action not in ("connect", "switch"):
        raise PanelError("Unknown VPN action.")
    if info["profile"] != mode:
        require_closed_app()
        select_profile(mode)
    info = status()
    if info["connected"] or info["profile"] != mode or on_eduroam():
        raise PanelError("Network or profile changed. Check eduVPN before connecting.")
    cli("connect", "--url", URL)
    info = status()
    if not info["connected"] or info["profile"] != mode:
        info["error"] = "Could not activate this profile. Open eduVPN to check your sign-in."
    return info


if __name__ == "__main__":
    action = sys.argv[1]
    # The native library logs to stdout even outside debug mode.
    output = os.fdopen(os.dup(1), "w")
    with open(os.devnull, "w") as sink:
        os.dup2(sink.fileno(), 1)
    try:
        with (Path(os.environ["XDG_RUNTIME_DIR"]) / "tu-eduvpn.lock").open("w") as lock:
            if action != "status":
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            result = run(action, sys.argv[2] if len(sys.argv) > 2 else "")
    except BlockingIOError:
        result = dict(error="Another VPN action is running.")
    except OtherSession as error:
        result = dict(error="" if action == "auto" else str(error))
    except PanelError as error:
        result = dict(error=str(error))
    except Exception:
        result = dict(error="Check your connection and TU profile in eduVPN.")
    print(json.dumps(result), file=output, flush=True)
