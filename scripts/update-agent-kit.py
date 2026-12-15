#!/usr/bin/env python3
"""Apply a fast-forward kit release without checking out a branch or touching the index."""

import argparse
import errno
import fcntl
import hashlib
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
STATE = Path.home() / ".local/state/agent-kit"
CURRENT = STATE / "approved-revision"
PENDING = STATE / "pending-revision"
APPROVED = "refs/heads/agent-kit/approved"
INCOMING = "refs/agent-kit/incoming"
FILES = (
    "agent/AGENTS.md", "agent/README.md", "agent/philosophy.md",
    "agent/fleet/README.md", "agent/fleet/WORKFLOW.md", "agent/fleet/ONBOARDING.md",
    "scripts/install-agent-kit.sh", "scripts/check-agent-kit.py", "scripts/office-preview.py",
    "scripts/check-office-skills.py", "scripts/check-agent-sudo.py", "scripts/check-html-report-kit.py",
    "scripts/update-agent-kit.py", "scripts/check-agent-kit-update.py", "docs/agent-kit-updates.md",
    "systemd/user/agent-kit-update.service", "systemd/user/agent-kit-update.timer",
)
SCOPE = (*FILES, "agent/skills", "agent/workflows")


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def read_revision(file):
    sha = file.read_text().strip()
    if not re.fullmatch("[0-9a-f]{40}", sha):
        raise ValueError(f"Expected a full approved commit ID in {file}")
    return sha


def manifest(revision):
    result = {}
    for entry in git("ls-tree", "-rz", revision, "--", *SCOPE).split(b"\0"):
        if not entry:
            continue
        header, name = entry.decode().split("\t", 1)
        mode, kind, oid = header.split()
        if kind != "blob" or mode not in ("100644", "100755"):
            raise ValueError(f"Unsupported kit entry: {name}")
        result[name] = (mode, oid)
    missing = set(FILES) - result.keys()
    if missing or "agent/skills/SOURCES.json" not in result or "agent/workflows/development.md" not in result:
        raise ValueError(f"Incomplete kit at {revision}. Check release contents before updating.")
    return result


def fingerprint(name):
    path = ROOT / name
    if path.resolve() != path or path.is_symlink():
        raise ValueError(f"Unexpected link at {name} or an ancestor")
    if not path.exists():
        return None
    if not path.is_file():
        raise ValueError(f"Expected regular file at {name}")
    data = path.read_bytes()
    oid = hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()
    return ("100755" if path.stat().st_mode & 0o100 else "100644", oid)


def plan(before, after):
    changes = []
    for name in sorted(before.keys() | after.keys()):
        local = fingerprint(name)
        if local == after.get(name):
            continue
        if local != before.get(name):
            raise ValueError(f"Local changes to {name}. Preserve and reconcile them before retrying.")
        changes.append(name)
    for skill in (ROOT / "agent/skills").glob("*/SKILL.md"):
        if str(skill.relative_to(ROOT)) not in before.keys() | after.keys():
            raise ValueError(f"Unmanaged shared skill at {skill}. Reconcile before updating.")
    return changes


def write_file(path, data, mode=0o600):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        staged = Path(tmp.name)
        try:
            tmp.write(data)
            tmp.flush()
            os.fchmod(tmp.fileno(), mode)
            staged.replace(path)
        finally:
            staged.unlink(missing_ok=True)


def install(check):
    command = ["bash", "scripts/install-agent-kit.sh"]
    if not check:
        subprocess.run(command, cwd=ROOT, check=True)
    subprocess.run([*command, "--check"], cwd=ROOT, check=True)


def update(check):
    old = read_revision(CURRENT)
    before = manifest(old)
    if check:
        if PENDING.exists():
            raise ValueError(f"Interrupted update to {read_revision(PENDING)}. Rerun the updater.")
        plan(before, before)
        install(True)
        print(f"Verified agent kit {old}")
        return

    # Finish a partially applied release before fetching a later one.
    if PENDING.exists():
        new = read_revision(PENDING)
    else:
        git("fetch", "--no-tags", "--no-recurse-submodules", "--no-write-fetch-head",
            "--refmap=", "origin", f"{APPROVED}:{INCOMING}")
        new = git("rev-parse", "--verify", INCOMING + "^{commit}").decode().strip()
    if subprocess.run(["git", "merge-base", "--is-ancestor", old, new], cwd=ROOT).returncode:
        raise ValueError(f"Refusing a non-fast-forward release: {old} -> {new}")
    after = manifest(new)
    changes = plan(before, after)
    if changes and git("diff", "--cached", "--name-only", "--", *changes):
        raise ValueError("An updated kit path has staged changes. Reconcile before retrying.")
    if new != old:
        write_file(PENDING, (new + "\n").encode())
    for name in changes:
        path = ROOT / name
        if fingerprint(name) != before.get(name):
            raise ValueError(f"Edited during update: {name}")
        if name in after:
            mode, oid = after[name]
            write_file(path, git("cat-file", "blob", oid), int(mode[-3:], 8))
        else:
            path.unlink()
    # Retry empty directory cleanup even if a previous run already removed files.
    for name in before.keys() - after.keys():
        parent = (ROOT / name).parent
        while ROOT / "agent/skills" in parent.parents:
            try:
                parent.rmdir()
            except FileNotFoundError:
                pass
            except OSError as error:
                if error.errno != errno.ENOTEMPTY:
                    raise
                break
            parent = parent.parent
    plan(after, after)
    install(new == old)
    for name in before.keys() - after.keys():
        if name.startswith("agent/skills/") and name.endswith("/SKILL.md"):
            link = Path.home() / ".claude/skills" / Path(name).parent.name
            if link.is_symlink() and link.readlink() == (ROOT / name).parent:
                raise ValueError(f"Stale kit link after update: {link}. Check local files and installer.")
    if new != old:
        write_file(CURRENT, (new + "\n").encode())
    PENDING.unlink(missing_ok=True)
    print(f"Verified agent kit {new}, updated {len(changes)} files.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="verify enrolled files and links offline from Git")
    args = parser.parse_args()
    with (STATE / "update.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        update(args.check)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        sys.exit(f"Agent kit update stopped: {error}")
