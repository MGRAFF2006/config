#!/usr/bin/env python3
"""Look up every listed Arch package in the current repositories and the AUR.

Needs network access and Python only, so it runs on any machine. It installs
nothing. A missing name makes pacman or yay reject the whole transaction.
"""

import json
from pathlib import Path
import re
import sys
import tarfile
import tempfile
import urllib.parse
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
MIRROR = "https://geo.mirror.pkgbuild.com"
OFFICIAL = ("common", "laptop-kde", "desktop-dwm", "hyprland-dms", "study", "asahi-build-arch")


def listed(path):
    lines = (line.split("#", 1)[0].strip() for line in path.read_text().splitlines())
    return [line for line in lines if line]


def fields(text):
    """Parse a repository desc file into its %NAME% sections."""
    sections = (block.strip().split("\n") for block in text.split("\n\n") if block.strip())
    return {name.strip("%"): values for name, *values in sections}


def official_packages():
    """Names pacman accepts, and which package replaced each retired name."""
    known, replaced = set(), {}
    for repo in ("core", "extra", "multilib"):
        with tempfile.TemporaryFile() as archive:
            with urllib.request.urlopen(f"{MIRROR}/{repo}/os/x86_64/{repo}.db", timeout=60) as response:
                archive.write(response.read())
            archive.seek(0)
            with tarfile.open(fileobj=archive) as database:
                for member in database:
                    if not member.name.endswith("/desc"):
                        continue
                    package = fields(database.extractfile(member).read().decode())
                    name = package["NAME"][0]
                    known.add(name)
                    known.update(package.get("GROUPS", []))
                    known.update(re.split("[<>=]", item)[0] for item in package.get("PROVIDES", []))
                    for item in package.get("REPLACES", []):
                        replaced[re.split("[<>=]", item)[0]] = name
    return known, replaced


def aur_packages(names):
    query = urllib.parse.urlencode([("arg[]", name) for name in names])
    with urllib.request.urlopen(f"https://aur.archlinux.org/rpc/v5/info?{query}", timeout=60) as response:
        result = json.load(response)
    if result["type"] == "error":
        raise SystemExit(f"AUR lookup failed: {result['error']}")
    return {package["Name"]: package for package in result["results"]}


def main():
    known, replaced = official_packages()
    missing = []
    for path in [ROOT / "packages" / f"{name}.txt" for name in OFFICIAL]:
        for name in listed(path):
            if name not in known:
                hint = f"; replaced by {replaced[name]}" if name in replaced else ""
                missing.append(f"{path.name}: {name} is not in the official repositories{hint}")
    for path in sorted((ROOT / "packages").glob("aur-*.txt")):
        names = listed(path)
        found = aur_packages(names)
        for name in names:
            if name not in found:
                hint = "; now an official package" if name in known else ""
                missing.append(f"{path.name}: {name} is not in the AUR{hint}")
            elif found[name]["OutOfDate"]:
                print(f"note: {path.name}: {name} is flagged out of date")
            elif not found[name]["Maintainer"]:
                print(f"note: {path.name}: {name} has no maintainer")
    if missing:
        sys.exit("\n".join(missing))
    print("PASS: every listed Arch package is available")


if __name__ == "__main__":
    main()
