#!/usr/bin/env python3
"""Show where machines differ from this repository. Reads only, changes nothing.

Usage: python3 scripts/drift-report.py [laptop] [desktop] [homelab-dev]

Without arguments all three are checked. Other machines are read over SSH, using
the machine name as the host. Exits 1 on drift and 2 if something was not checked.
"""
from collections import Counter
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

MACHINES = {
    "laptop": ("common", "laptop-kde", "aur-common", "aur-laptop", "hyprland-dms", "aur-hyprland-dms"),
    "desktop": ("common", "desktop-dwm", "aur-common", "aur-desktop"),
    "homelab-dev": ("debian-homelab-dev",),
}
HYPRLAND = ("hyprland-dms", "aur-hyprland-dms")  # Optional on the desktop.
LINK_ROOTS = (".", ".config", ".config/systemd/user", ".local/bin", ".local/share/applications", ".claude", ".ssh")
SHOWN = 8


class NotChecked(Exception):
    """A command failed, so its silence must not look like a clean result."""


def run(*command, cwd=None):
    result = subprocess.run(command, cwd=cwd, capture_output=True, text=True)
    return result.stdout if result.returncode == 0 else None


def need(*command, cwd=None):
    result = subprocess.run(command, cwd=cwd, capture_output=True, text=True)
    if result.returncode:
        raise NotChecked(f"{' '.join(command[:2])} failed: {result.stderr.strip()[-200:]}")
    return result.stdout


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
        return need("git", *arguments, cwd=repo)

    findings = []
    remote = run("git", "ls-remote", "origin", "refs/heads/master", cwd=repo)
    latest = remote.split()[0] if remote else None
    if latest is None:
        findings.append("could not ask GitHub for the current master; comparing with the last fetch")
    elif run("git", "cat-file", "-e", latest, cwd=repo) is None:
        findings.append("master has commits this checkout has not fetched")
        latest = None
    master = latest or "refs/remotes/origin/master"
    ahead, behind = map(int, git("rev-list", "--left-right", "--count", f"HEAD...{master}").split())
    if ahead or behind:
        findings.append(f"checkout is {behind} commits behind master and {ahead} ahead")
    unpushed = git("log", "--branches", "HEAD", "--not", "--remotes", "--format=%h %s").splitlines()
    if unpushed:
        findings.append(listing("commits that exist on no remote", unpushed))

    if stashes := git("stash", "list", "--format=%s").splitlines():
        findings.append(listing("stashes", stashes))

    in_master = {}
    for entry in git("ls-tree", "-rz", master).split("\0"):
        if entry:
            meta, path = entry.split("\t", 1)
            in_master[path] = meta.split()[2]
    changed = set()
    for command in (("diff", "--name-only", "-z", "HEAD"), ("ls-files", "-o", "--exclude-standard", "-z")):
        changed.update(path for path in git(*command).split("\0") if path)
    unique, missing = [], []
    for path in sorted(changed):
        file = Path(repo, path)
        if file.is_symlink():
            same = path in in_master and git("cat-file", "blob", in_master[path]) == os.readlink(file)
        elif file.is_file():
            same = git("hash-object", "--", path).strip() == in_master.get(path)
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


def check_links(repo):
    findings = []
    dangling = set()
    for root in LINK_ROOTS:
        directory = Path.home() / root
        for link in directory.iterdir() if directory.is_dir() else ():
            if link.is_symlink() and not link.exists() and link.resolve().is_relative_to(repo):
                dangling.add(str(link.relative_to(Path.home())))
    if dangling:
        findings.append(listing("links to files that no longer exist", sorted(dangling)))
    return findings


def check_linker(repo, machine):
    # Old linkers ignore --check and install instead. Only run one that was
    # published together with its helpers and is known to support the option.
    for path in ("scripts/link-home.sh", "scripts/configure-ssh.py", "scripts/install-agent-kit.sh"):
        published = {run("git", "rev-parse", "-q", "--verify", f"refs/remotes/origin/{branch}:{path}", cwd=repo)
                     for branch in ("master", "agent-kit/approved")} - {None}
        if need("git", "hash-object", "--", path, cwd=repo) not in published:
            raise NotChecked(f"{path} differs from master, so it was not run")
    linker = repo / "scripts/link-home.sh"
    if "--dry-run|--check)" not in linker.read_text():
        raise NotChecked("this linker has no --check option")
    result = subprocess.run(["bash", str(linker), machine, "--check"], capture_output=True, text=True)
    # Other output, such as the Tailscale device list, is only information.
    problems = result.stderr.splitlines() if result.returncode else []
    problems += [line for line in result.stdout.splitlines()
                 if line.startswith(("MISSING", "RETIRED", "CHECK", "DUPLICATE", "SHARED"))]
    if result.returncode and not problems:
        problems = [f"it failed without details (exit {result.returncode})"]
    return [listing("problems from the linker", problems)] if problems else []


def check_packages(repo, machine):
    if shutil.which("pacman"):
        # -T also accepts a package that provides the listed name.
        lists = MACHINES[machine]
        if machine == "desktop" and run("pacman", "-Q", "hyprland"):
            lists += HYPRLAND

        def absent(names):
            result = subprocess.run(["pacman", "-T", *names], capture_output=True, text=True)
            if result.returncode not in (0, 127):  # 127 means some are missing.
                raise NotChecked(f"pacman failed: {result.stderr.strip()[-200:]}")
            return result.stdout.split()
    elif shutil.which("dpkg-query"):
        lists = MACHINES[machine]

        def absent(names):
            installed = need("dpkg-query", "-W", "-f", "${Package} ${db:Status-Status}\n")
            present = {line.split()[0] for line in installed.splitlines() if line.endswith(" installed")}
            return [name for name in names if name not in present]
    else:
        raise NotChecked("no supported package manager found")
    wanted = set()
    for name in lists:
        text = need("git", "show", f"refs/remotes/origin/master:packages/{name}.txt", cwd=repo)
        wanted.update(line.split("#")[0].strip() for line in text.splitlines())
    missing = absent(sorted(wanted - {""}))
    return [listing("listed packages not installed", missing)] if missing else []


def probe(machine):
    repo = Path.home() / "Documents/config"
    os.environ["GIT_TERMINAL_PROMPT"] = "0"
    os.environ["GIT_OPTIONAL_LOCKS"] = "0"
    findings, unchecked = [], []
    for name, check in (("Git", lambda: check_git(repo)), ("links", lambda: check_links(repo)),
                        ("linker", lambda: check_linker(repo, machine)),
                        ("packages", lambda: check_packages(repo, machine))):
        try:
            findings += check()
        except (NotChecked, OSError) as error:
            unchecked.append(f"{name}: {error}")
    return {"findings": findings, "unchecked": unchecked}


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
            report = json.loads(result.stdout.splitlines()[-1])
            findings, unchecked = report["findings"], report["unchecked"]
        except (subprocess.TimeoutExpired, IndexError, ValueError) as error:
            reason = "timed out" if isinstance(error, subprocess.TimeoutExpired) else result.stderr.strip()[-200:]
            print(f"{machine}: not checked ({reason or 'no answer'})")
            status = 2
            continue
        print(f"{machine}: {'matches master' if not findings + unchecked else ''}".rstrip())
        for finding in findings:
            print(f"  - {finding}")
        for problem in unchecked:
            print(f"  ! not checked, {problem}")
        status = max(status, 2 if unchecked else 1 if findings else 0)
    return status


if __name__ == "__main__":
    sys.exit(main())
