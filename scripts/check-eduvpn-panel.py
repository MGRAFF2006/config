#!/usr/bin/env python3
"""Exercise the bar helper against a private eduVPN profile and fake CLIs."""
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile


CONTROL = Path(__file__).resolve().parents[1] / "home/.config/DankMaterialShell/plugins/tuVpn/control.py"
URL = "https://eduvpn.tu-dortmund.de/"
UUID = "da148eb1-2be2-4521-b174-7d12267eed8d"


def main():
    with tempfile.TemporaryDirectory(prefix="eduvpn-panel-") as directory:
        root = Path(directory)
        config = root / ".config/eduvpn"
        config.mkdir(parents=True)
        (config / "uuid").write_text(UUID)
        env = dict(HOME=directory, XDG_CONFIG_HOME=str(config.parent), XDG_RUNTIME_DIR=directory, PATH=directory)

        def save(profile, server="1," + URL):
            profiles = {"current": profile, "map": {
                "split-tunnel": {"default_gateway": False}, "full": {"default_gateway": True},
            }}
            record = {"profiles": profiles, "expire_time": "2099-12-24T11:00:00Z"}
            state = {"last_chosen_id": server, "server_list": {server: record}}
            (config / "state.json").write_text(json.dumps({"v2": state}))

        # No system programs are reachable through PATH. Both stubs use only shell builtins.
        (root / "nmcli").write_text("""#!/bin/sh
if [ "$3" = "ACTIVE,SSID" ]; then
    echo "no:eduroam"
    echo "yes:$SSID"
    exit 0
fi
echo "51f18602-4067-4ffe-afcb-f5ed25bc1dbc:Other VPN:vpn:activated"
if read -r uuid < active; then echo "$uuid:eduVPN:wireguard:activated"; fi
exit 0
""")
        (root / "eduvpn-cli").write_text("""#!/bin/sh
echo "$*" >> calls
echo "private-cli-output" >&2
if [ -f stalled ]; then exit 0; fi
case "$1" in
    connect) echo "$VPN_UUID" > active ;;
    disconnect) : > active ;;
    *) exit 1 ;;
esac
""")
        (root / "busctl").write_text("""#!/bin/sh
if [ -f gui ]; then echo "b true"; else echo "b false"; fi
""")
        for program in ("nmcli", "eduvpn-cli", "busctl"):
            (root / program).chmod(0o700)
        env.update(VPN_UUID=UUID, SSID="other")
        active = root / "active"
        active.touch()
        calls = root / "calls"
        calls.touch()

        def run(action, *args, error=False):
            calls.write_text("")
            process = subprocess.run([sys.executable, str(CONTROL), action, *args], env=env, cwd=root,
                                     capture_output=True, text=True, timeout=5)
            assert "private-cli-output" not in process.stdout + process.stderr
            result = json.loads(process.stdout)
            assert bool(result["error"]) == error, (action, result)
            return result

        for profile in ("split-tunnel", "full"):
            save(profile)
            assert run("status")["connected"] is False
            assert run("connect", profile)["connected"] is True
            assert calls.read_text().splitlines() == ["connect --url " + URL]
            status = run("status")
            assert status["connected"] is True and status["profile"] == profile
            assert not calls.read_text()
            assert run("disconnect")["connected"] is False
            assert calls.read_text().splitlines() == ["disconnect"]

        save("split-tunnel")
        run("connect", "unknown", error=True)
        assert not calls.read_text()
        active.write_text(UUID + "\n")
        (root / "gui").touch()
        run("switch", "full", error=True)
        assert not calls.read_text(), "Keep the tunnel active while the GUI owns the profile"
        (root / "gui").unlink()
        active.write_text("")

        # Exercise the installed client's profile setter on a disposable config.
        if importlib.util.find_spec("eduvpn"):
            active.write_text(UUID + "\n")
            for target in ("full", "split-tunnel"):
                switched = run("switch", target)
                assert switched["connected"] and switched["profile"] == target
                assert calls.read_text().splitlines() == ["disconnect", "connect --url " + URL]
            run("disconnect")

        (root / "stalled").touch()
        assert run("connect", "split-tunnel", error=True)["connected"] is False
        assert calls.read_text(), "Test must reach the silent CLI failure"
        (root / "stalled").unlink()

        active.write_text(UUID + "\n")
        assert run("auto")["connected"] is True
        assert not calls.read_text(), "A visible but inactive eduroam must not trigger disconnect"
        env["SSID"] = "eduroam"
        assert run("auto")["connected"] is False
        assert calls.read_text().splitlines() == ["disconnect"]
        run("connect", "split-tunnel", error=True)
        assert not calls.read_text(), "Block activation on eduroam"

        active.write_text("4476a827-c2d9-43fe-8151-bedbc1711c65\n")
        run("auto")
        assert not calls.read_text(), "A matching display name alone cannot identify the tunnel"
        active.write_text(UUID + "\n")
        save("split-tunnel", "1,https://other.example/")
        run("auto")
        assert not calls.read_text(), "Another institution owns the active session"
        run("disconnect", error=True)
        assert not calls.read_text()

    print("PASS: eduVPN bar controls, both profiles, failed activation and eduroam policy")


if __name__ == "__main__":
    main()
