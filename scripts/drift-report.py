#!/usr/bin/env python3
"""Show where machines differ from this repository. Reads only, changes nothing.

Usage: python3 scripts/drift-report.py [laptop] [desktop] [homelab-dev]

Without arguments all three are checked. Other machines are read over SSH, using
the machine name as the host. Exits 1 on drift and 2 if a machine was not checked.
"""
from collections import Counter
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

MACHINES = {
    "laptop": ("common", "laptop-kde", "aur-common", "aur-laptop"),
    "desktop": ("common", "desktop-dwm", "aur-common", "aur-desktop"),
    "homelab-dev": ("debian-homelab-dev",),
}
HYPRLAND = ("hyprland-dms", "aur-hyprland-dms")
LINK_ROOTS = (".", ".config", ".config/systemd/user", ".local/bin", ".local/share/applications", ".claude", ".ssh")
SHOWN = 8


def run(*command, cwd=None):
    result = subprocess.run(command, cwd=cwd, capture_output=True, text=True)
    return result.stdout if result.returncode == 0 else None


def listing(title, items, total=None):
    more = f", and {len(items) - SHOWN} more" if len(items) > SHOWN else ""
    return f"{total or len(items)} {title}: {', '.join(items[:SHOWN])}{more}"


def files(title, paths):
    if len(paths) <= SHOWN:
        return listing(title, paths)
    folders = Counter(path.split("/")[0] + "/" if "/" in path else path for path in paths)
    return listing(title, [f"{name} ({count})" if name.endswith("/") else name
                           for name, count in folders.most_common()], len(paths))


def check_git(repo):
    def git(*arguments):
        return run("git", *arguments, cwd=repo)

    findings = []
    remote = git("ls-remote", "origin", "refs/heads/master")
    latest = remote.split()[0] if remote else None
    if latest is None:
        findings.append("could not ask GitHub for the current master; comparing with the last fetch")
    elif git("cat-file", "-e", latest) is None:
        findings.append("master has commits this checkout has not fetched")
        latest = None
    master = latest or "refs/remotes/origin/master"
    counts = git("rev-list", "--left-right", "--count", f"HEAD...{master}")
    if counts is None:
        return findings + ["origin/master is missing"]
    ahead, behind = map(int, counts.split())
    if ahead or behind:
        findings.append(f"checkout is {behind} commits behind master and {ahead} ahead")
    unpushed = (git("log", "--branches", "HEAD", "--not", "--remotes", "--format=%h %s") or "").splitlines()
    if unpushed:
        findings.append(listing("commits that exist on no remote", unpushed))

    in_master = {}
    for entry in (git("ls-tree", "-rz", master) or "").split("\0"):
        if entry:
            meta, path = entry.split("\t", 1)
            in_master[path] = meta.split()[2]
    changed = set()
    for command in (("diff", "--name-only", "-z", "HEAD"), ("ls-files", "-o", "--exclude-standard", "-z")):
        changed.update(path for path in (git(*command) or "").split("\0") if path)
    unique, missing = [], []
    for path in sorted(changed):
        file = Path(repo, path)
        if file.is_symlink():
            same = path in in_master and git("cat-file", "blob", in_master[path]) == os.readlink(file)
        elif file.is_file():
            same = (git("hash-object", "--", path) or "").strip() == in_master.get(path)
        elif file.is_dir():
            continue  # A nested repository keeps its own history.
        else:
            if path in in_master:
                missing.append(path)
            continue
        if not same:
            unique.append(path)
    if unique:
        findings.append(files("uncommitted files that differ from master", unique))
    if missing:
        findings.append(files("files deleted here but present in master", missing))
    return findings


def check_links(repo, machine):
    findings = []
    result = subprocess.run(["bash", str(repo / "scripts/link-home.sh"), machine, "--check"],
                            capture_output=True, text=True)
    wrong = [line for line in result.stdout.splitlines() if re.match(r"(MISSING|RETIRED|CHECK)", line)]
    if wrong:
        findings.append(listing("problems from the linker", wrong))
    elif result.returncode:
        findings.append(f"the linker check failed: {result.stderr.strip()[-200:]}")
    dangling = set()
    for root in LINK_ROOTS:
        directory = Path.home() / root
        for link in directory.iterdir() if directory.is_dir() else ():
            if link.is_symlink() and not link.exists() and link.resolve().is_relative_to(repo):
                dangling.add(str(link.relative_to(Path.home())))
    if dangling:
        findings.append(listing("links to files that no longer exist", sorted(dangling)))
    return findings


def check_packages(repo, machine):
    if shutil.which("pacman"):
        # -T also accepts a package that provides the listed name.
        lists = MACHINES[machine] + (HYPRLAND if run("pacman", "-Q", "hyprland") else ())
        def absent(names):
            return subprocess.run(["pacman", "-T", *names], capture_output=True, text=True).stdout.split()
    elif shutil.which("dpkg-query"):
        lists = MACHINES[machine]
        def absent(names):
            installed = run("dpkg-query", "-W", "-f", "${Package} ${db:Status-Status}\n") or ""
            present = {line.split()[0] for line in installed.splitlines() if line.endswith(" installed")}
            return [name for name in names if name not in present]
    else:
        return ["no supported package manager found"]
    wanted = set()
    for name in lists:
        text = run("git", "show", f"refs/remotes/origin/master:packages/{name}.txt", cwd=repo)
        if text is None:
            return [f"packages/{name}.txt is not on master"]
        wanted.update(line.split("#")[0].strip() for line in text.splitlines())
    missing = absent(sorted(wanted - {""}))
    return [listing("listed packages not installed", missing)] if missing else []


def probe(machine):
    repo = Path.home() / "Documents/config"
    if not (repo / ".git").exists():
        return ["~/Documents/config is not a Git checkout"]
    os.environ["GIT_TERMINAL_PROMPT"] = "0"
    os.environ["GIT_OPTIONAL_LOCKS"] = "0"
    return check_git(repo) + check_links(repo, machine) + check_packages(repo, machine)


def this_machine():
    if os.environ.get("MACHINE_TYPE"):
        return os.environ["MACHINE_TYPE"]
    status = run("tailscale", "status", "--json") if shutil.which("tailscale") else None
    return json.loads(status)["Self"]["HostName"] if status else None


def main():
    arguments = sys.argv[1:]
    if arguments[:1] == ["--probe"]:
        print(json.dumps(probe(arguments[1])))
        return 0
    if unknown := set(arguments) - set(MACHINES):
        print(f"Unknown machine: {', '.join(sorted(unknown))}\n{__doc__}", file=sys.stderr)
        return 2
    local, status = this_machine(), 0
    source = Path(__file__).read_text()
    for machine in arguments or MACHINES:
        command = [sys.executable, "-", "--probe", machine]
        if machine != local:
            command = ["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=10", machine,
                       f"python3 - --probe {machine}"]
        try:
            result = subprocess.run(command, input=source, capture_output=True, text=True, timeout=180)
            findings = json.loads(result.stdout.splitlines()[-1])
        except (subprocess.TimeoutExpired, IndexError, ValueError) as error:
            reason = "timed out" if isinstance(error, subprocess.TimeoutExpired) else result.stderr.strip()[-200:]
            print(f"{machine}: not checked ({reason or 'no answer'})")
            status = 2
            continue
        print(f"{machine}: {'matches master' if not findings else ''}".rstrip())
        for finding in findings:
            print(f"  - {finding}")
        if findings:
            status = max(status, 1)
    return status


if __name__ == "__main__":
    sys.exit(main())
