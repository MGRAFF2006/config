#!/usr/bin/env python3
"""Check this host's existing agent access without prompts or configuration changes."""

import json
from pathlib import Path
import subprocess
import sys


def run(*args):
    return subprocess.run(args, stdin=subprocess.DEVNULL, capture_output=True,
                          text=True, timeout=15, check=False)


def main():
    if len(sys.argv) != 1:
        raise SystemExit("Run without arguments on the machine you need to administer.")
    status = run("tailscale", "status", "--json")
    if status.returncode:
        raise SystemExit("Cannot verify the local Tailscale identity.")
    local = json.loads(status.stdout)["Self"]
    host = local["HostName"]
    if host not in {"laptop", "homelab-dev", "homelab-services", "desktop"}:
        raise SystemExit(f"No agent access procedure for {host}.")
    user = run("id", "-un").stdout.strip()
    check = ("/usr/bin/sudo", "-n", "-k", "/usr/bin/true")
    if user == "agent":
        if run(*check).returncode:
            raise SystemExit(f"{host}: agent sudo check failed.")
        print(f"{host}: agent sudo verified in this session.")
        return
    if user != "humunkulud":
        raise SystemExit(f"{host}: unexpected local account. Check the fleet record.")

    # Only test the local account switch on a host where it is already authorized.
    if host == "homelab-dev" and not run("/usr/bin/sudo", "-n", "-k", "-u", "agent",
                                         "--", *check).returncode:
        print(f"{host}: local agent sudo verified via the existing admin account.")
        return

    alias = f"agent-{host}"
    ssh = ["ssh", "-T", "-o", "BatchMode=yes", "-o", "StrictHostKeyChecking=yes",
           "-o", "ConnectTimeout=5", "-o", "ClearAllForwardings=yes",
           "-o", "ForwardAgent=no", "-o", "ControlPath=none"]
    config = Path(__file__).resolve().parents[1] / "ssh" / "agent-fleet.conf"
    if config.is_file():
        ssh.extend(["-F", str(config)])
    resolved = run(*ssh, "-G", alias)
    options = dict(line.split(" ", 1) for line in resolved.stdout.splitlines() if " " in line)
    if (resolved.returncode or options.get("user") != "agent"
            or options.get("hostname") not in local["TailscaleIPs"]):
        raise SystemExit(f"{host}: {alias} does not resolve to the local agent account.")
    result = run(*ssh, alias, 'test "$(/usr/bin/id -un)" = agent && /usr/bin/sudo -n -k /usr/bin/true')
    if result.returncode == 255:
        raise SystemExit(f"{host}: SSH access to {alias} failed. Check connectivity and enrollment.")
    if result.returncode:
        raise SystemExit(f"{host}: agent identity or non-interactive sudo check failed.")
    print(f"{host}: agent sudo verified via {alias}.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, subprocess.TimeoutExpired) as exc:
        raise SystemExit(f"Agent access check incomplete ({type(exc).__name__}).") from None
