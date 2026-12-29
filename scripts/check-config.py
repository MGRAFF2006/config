#!/usr/bin/env python3
"""Portable repository checks: no packages installed and no services changed."""

import ast
import json
from pathlib import Path
import re
import subprocess
import tomllib


ROOT = Path(__file__).resolve().parents[1]


def main():
    shell = []
    for directory in ("scripts", "home", "headless", "system", "systemd", "ssh", "tailscale", "packages", "agent"):
        for path in sorted((ROOT / directory).rglob("*")):
            if any(part in (".git", "__pycache__", "src", "pkg", "hyprsplit") for part in path.parts):
                continue
            if path.is_symlink():
                assert path.exists(), f"Broken source link: {path.relative_to(ROOT)}"
                continue
            if not path.is_file() or path.suffix in (".pyc", ".patch"):
                continue
            with path.open("rb") as stream:
                first = stream.readline().decode("utf-8", errors="replace").strip()
            if path.suffix == ".py" or first in ("#!/usr/bin/env python3", "#!/usr/bin/python3"):
                ast.parse(path.read_text(), filename=str(path))
            elif path.suffix == ".json":
                json.loads(path.read_text())
            elif path.suffix == ".toml":
                tomllib.loads(path.read_text())
            else:
                if path.name == "PKGBUILD" or path.suffix == ".sh" or first in ("#!/usr/bin/env bash", "#!/bin/bash", "#!/bin/sh"):
                    subprocess.run(["bash", "-n", str(path)], check=True)
                    if path.suffix == ".sh" and (directory == "scripts" or path.parent.name == "aur-builds"):
                        shell.append(str(path))
    package_lists = {}
    for path in sorted((ROOT / "packages").glob("*.txt")):
        seen = set()
        for line in path.read_text().splitlines():
            package = line.split("#", 1)[0].strip()
            if not package:
                continue
            assert re.fullmatch(r"[a-zA-Z0-9@._+:-]+", package), f"Invalid package in {path.name}: {package}"
            assert package not in seen, f"Duplicate package in {path.name}: {package}"
            seen.add(package)
        package_lists[path.stem] = seen
    native = set().union(*(package_lists[name] for name in ("common", "laptop-kde", "desktop-dwm", "hyprland-dms", "study")))
    aur = set().union(*(packages for name, packages in package_lists.items() if name.startswith("aur-")))
    assert not native & aur, f"Packages listed for both pacman and AUR: {sorted(native & aur)}"
    subprocess.run(["shellcheck", "--severity=warning", *shell], check=True)
    for check in (
        "check-agent-kit.py",
        "check-agent-kit-update.py",
        "check-agent-roadmap.py",
        "check-asahi-build.py",
        "check-deployment.py",
        "check-drift-report.py",
        "check-dms-config.py",
        "check-dms-network-status.py",
        "check-eduvpn-panel.py",
        "check-hyprland-packages.py",
        "check-desktop-appearance.py",
        "check-desktop-app-themes.py",
        "check-folder-icons.py",
        "check-howdy-ir.py",
        "check-howdy-dual.py",
        "check-dms-smooth-sliders.py",
        "check-dms-greeter-theme.py",
        "check-dms-greeter-ui.py",
        "check-dms-greeter-watch.py",
        "check-pypdfium2-hold.py",
    ):
        subprocess.run(["python3", str(ROOT / "scripts" / check)], check=True)
    subprocess.run(["python3", str(ROOT / "scripts/check-dms-launcher-text.py"), "--self-test"], check=True)
    subprocess.run(["python3", str(ROOT / "scripts/check-personal-sync.py")], check=True)
    print("PASS: shell/Python syntax, JSON/TOML, package lists, shellcheck, deployment checks")


if __name__ == "__main__":
    main()
