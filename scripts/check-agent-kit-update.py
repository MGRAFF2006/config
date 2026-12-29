#!/usr/bin/env python3
"""Exercise the actual updater and installer with a local Git remote and disposable home."""

import os
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tempfile


def main():
    source = Path(__file__).resolve().parents[1]
    with tempfile.TemporaryDirectory(prefix="kit-update-check-") as directory:
        root = Path(directory)
        remote = root / "release"
        home = root / "home"
        live = home / "Documents/config"
        tools = root / "bin"
        for folder in (tools, remote, live.parent):
            folder.mkdir(parents=True)
        for tool in ("systemctl", "ssh", "rsync", "syncthing", "tmux", "tailscale"):
            stub = tools / tool
            stub.write_text("#!/bin/sh\nexit 0\n")
            stub.chmod(0o755)
        env = dict(HOME=str(home), PATH=f"{tools}:/usr/bin:/bin", GIT_CONFIG_NOSYSTEM="1",
                   GIT_AUTHOR_NAME="Fixture", GIT_AUTHOR_EMAIL="fixture@example.invalid",
                   GIT_COMMITTER_NAME="Fixture", GIT_COMMITTER_EMAIL="fixture@example.invalid")

        def run(*cmd, cwd=remote, fails=None):
            result = subprocess.run(cmd, cwd=cwd, env=env, text=True, capture_output=True)
            if fails is None:
                assert result.returncode == 0, (cmd, result.stdout, result.stderr)
            else:
                assert result.returncode != 0 and fails in result.stderr, (cmd, result.stdout, result.stderr)
            return result.stdout.strip()

        def commit(title):
            run("git", "add", ".")
            run("git", "commit", "-qm", title)
            return run("git", "rev-parse", "HEAD")

        def update(*args, **kwargs):
            return run(sys.executable, "-B", "scripts/update-agent-kit.py", *args, cwd=live, **kwargs)

        # Only commit artificial data and the two programs under test.
        names = runpy.run_path(str(source / "scripts/update-agent-kit.py"))["FILES"]
        for name in (*names, "agent/skills/SOURCES.json", "agent/workflows/development.md",
                     "agent/fleet/machines/desktop.md"):
            path = remote / name
            path.parent.mkdir(parents=True, exist_ok=True)
            if name in ("scripts/update-agent-kit.py", "scripts/install-agent-kit.sh"):
                shutil.copyfile(source / name, path)
            else:
                path.write_text("fixture")
        run("git", "init", "-q", "-b", "agent-kit/approved")
        old = commit("Original kit")
        run("git", "clone", "-q", str(remote), str(live))
        run("bash", "scripts/install-agent-kit.sh", cwd=live)
        state = home / ".local/state/agent-kit"
        state.mkdir(parents=True)
        current = state / "approved-revision"
        current.write_text(old + "\n")
        update("--check")

        (live / "unrelated").write_text("staged")
        run("git", "add", "unrelated", cwd=live)
        index = (live / ".git/index").read_bytes()
        (live / "unrelated").write_text("unstaged")
        root_doc = live / "agent/AGENTS.md"
        sibling = live / "agent/README.md"
        for name in ("agent/AGENTS.md", "agent/README.md", "agent/fleet/machines/desktop.md"):
            (remote / name).write_text("approved\n")
        skill = remote / "agent/skills/takeover"
        skill.mkdir()
        (skill / "SKILL.md").write_text("new skill")
        new = commit("Revised kit")
        remote.rename(root / "offline")
        update(fails="fetch")
        assert current.read_text().strip() == old
        (root / "offline").rename(remote)

        saved = sibling.read_bytes()
        sibling.unlink()
        sibling.symlink_to(live / "unrelated")
        update(fails="Unexpected link")
        sibling.unlink()
        sibling.write_text("local work")
        update(fails="Local changes")
        assert root_doc.read_bytes() == b"fixture"
        assert sibling.read_text() == "local work"
        sibling.write_bytes(saved)
        # Simulate interruption after the first atomic replacement, then a later release.
        (state / "pending-revision").write_text(new + "\n")
        root_doc.write_text("approved\n")
        shutil.rmtree(skill)
        installer = remote / "scripts/install-agent-kit.sh"
        with installer.open("a") as out:
            out.write("\n# New installer revision\n")
        latest = commit("Next release")
        update("--check", fails="Interrupted update")
        # Even an otherwise successful installation must keep the previous
        # marker if readiness cannot be verified.
        (tools / "tailscale").write_text("#!/bin/sh\nexit 1\n")
        update(fails="--check")
        assert current.read_text().strip() == old
        (tools / "tailscale").write_text("#!/bin/sh\nexit 0\n")
        update()
        assert current.read_text().strip() == new
        assert sibling.read_text() == "approved\n"
        assert (home / ".claude/skills/takeover/SKILL.md").read_text() == "new skill"
        update()
        assert current.read_text().strip() == latest
        assert not (live / "agent/skills/takeover/SKILL.md").exists()
        assert not (home / ".claude/skills/takeover").is_symlink()
        assert (live / "agent/fleet/machines/desktop.md").read_bytes() == b"fixture"
        assert (live / "unrelated").read_text() == "unstaged"
        assert (live / ".git/index").read_bytes() == index
        assert run("git", "rev-parse", "HEAD", cwd=live) == old
        update("--check")
        run("git", "switch", "-q", "--detach", old)
        run("git", "branch", "-f", "agent-kit/approved", old)
        update(fails="non-fast-forward")
        assert current.read_text().strip() == latest
        print("PASS: offline retry, edit conflict, interrupted update, catch-up, scope, index and rewind")


if __name__ == "__main__":
    main()
