#!/usr/bin/env python3
"""Exercise the drift report against a throwaway home and remote."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

SCRIPT = Path(__file__).resolve().with_name("drift-report.py")


def main():
    with tempfile.TemporaryDirectory(prefix="drift-report-") as directory:
        home = Path(directory).resolve()
        repo, origin, binaries = home / "Documents/config", home / "origin.git", home / "bin"
        env = {**os.environ, "HOME": str(home), "GIT_CONFIG_GLOBAL": os.devnull,
               "PATH": f"{binaries}:{os.environ['PATH']}"}
        for role in ("AUTHOR", "COMMITTER"):
            env |= {f"GIT_{role}_NAME": "test", f"GIT_{role}_EMAIL": "test@example.invalid"}

        def git(*arguments, cwd=repo):
            subprocess.run(["git", *arguments], cwd=cwd, env=env, check=True, capture_output=True)

        def report(unchecked=()):
            before = subprocess.check_output(["git", "status", "--porcelain"], cwd=repo, env=env)
            # Remote machines receive the script on standard input, so do the same here.
            result = subprocess.run([sys.executable, "-", "--probe", "laptop"], input=SCRIPT.read_text(),
                                    env=env, capture_output=True, text=True, check=True)
            assert subprocess.check_output(["git", "status", "--porcelain"], cwd=repo, env=env) == before
            answer = json.loads(result.stdout)
            assert len(answer["unchecked"]) == len(unchecked), answer
            for expected, problem in zip(unchecked, answer["unchecked"]):
                assert expected in problem, answer
            return "\n".join(answer["findings"])

        binaries.mkdir()
        # Like pacman -T: print what is missing and exit 127. Only "present" is installed.
        (binaries / "pacman").write_text('#!/bin/sh\n[ "$1" = -T ] || exit 1\nshift\nstatus=0\n'
                                         'for name; do [ "$name" = present ] || { echo "$name"; status=127; }; done\n'
                                         'exit $status\n')
        (binaries / "pacman").chmod(0o755)
        (repo / "packages").mkdir(parents=True)
        (repo / "scripts").mkdir()
        for name in ("common", "laptop-kde", "aur-common", "aur-laptop", "hyprland-dms", "aur-hyprland-dms"):
            (repo / f"packages/{name}.txt").write_text("# comment\npresent\n")
        linker = repo / "scripts/link-home.sh"
        linker.write_text("# --dry-run|--check)\necho OK .zshrc\n")
        (repo / "scripts/configure-ssh.py").write_text("")
        (repo / "scripts/install-agent-kit.sh").write_text("")
        (repo / "kept").write_text("one\n")
        git("init", "-q", "--bare", "-b", "master", str(origin), cwd=home)
        git("init", "-q", "-b", "master")
        git("remote", "add", "origin", str(origin))
        git("add", "-A")
        git("commit", "-qm", "First")
        git("push", "-q", "-u", "origin", "master")
        assert report() == "", report()

        # A copy of a file that master already has is not unique work.
        (repo / "later").write_text("later\n")
        git("add", "later")
        git("commit", "-qm", "Later")
        git("push", "-q")
        git("reset", "-q", "HEAD~1")
        assert report() == "checkout is 1 commits behind master and 0 ahead", report()

        (repo / "later").write_text("edited\n")
        (repo / "kept").unlink()
        (repo / "only here").write_text("unique\n")
        (repo / "packages/common.txt").write_text("not on master\n")
        text = report()
        assert "3 uncommitted files that differ from master: later, only here, packages/common.txt" in text, text
        assert "1 files deleted here but present in master: kept" in text, text
        assert "not on master" not in text, text  # Package lists come from master.

        git("commit", "-qam", "Local only")
        (home / ".config").mkdir()
        (home / ".config/gone").symlink_to(repo / "removed")
        (home / ".config/other").symlink_to(home / "unrelated")
        text = report()
        assert "1 commits that exist on no remote" in text and "Local only" in text, text
        assert "1 links to files that no longer exist: .config/gone" in text, text

        # A linker that is not the published one may install, so it must not run.
        published = linker.read_text()
        linker.write_text(f"touch {home}/linker-ran\n")
        report(unchecked=["scripts/link-home.sh differs from master"])
        git("commit", "-qam", "Old linker")
        git("push", "-q", "--force")
        report(unchecked=["no --check option"])
        assert not (home / "linker-ran").exists()
        linker.write_text(published + "echo '100.64.0.1 phone offline'\necho 'MISSING or different link: .bashrc'\necho 'No SSH includes' >&2\nexit 1\n")
        git("commit", "-qam", "Linker with findings")
        git("push", "-q")
        text = report()
        assert "2 problems from the linker: No SSH includes, MISSING or different link: .bashrc" in text, text

        # Failed commands must never look like a clean machine.
        working = (binaries / "pacman").read_text()
        (binaries / "pacman").write_text("#!/bin/sh\necho broken >&2\nexit 1\n")
        report(unchecked=["packages: pacman failed: broken"])
        (binaries / "pacman").write_text(working)

        # Another machine pushed: the report must not claim to be up to date.
        other = home / "other"
        git("clone", "-q", str(origin), str(other), cwd=home)
        (other / "packages/common.txt").write_text("absent\n")
        git("commit", "-qam", "Need a package", cwd=other)
        git("push", "-q", cwd=other)
        assert "master has commits this checkout has not fetched" in report()
        git("fetch", "-q")
        assert "1 listed packages not installed: absent" in report()
        (repo / ".git/index").write_text("corrupt")
        result = subprocess.run([sys.executable, "-", "--probe", "laptop"], input=SCRIPT.read_text(),
                                env=env, capture_output=True, text=True, check=True)
        assert json.loads(result.stdout)["unchecked"][0].startswith("Git: git "), result.stdout
    print("PASS: drift report for Git state, links and packages, without changing the checkout")


if __name__ == "__main__":
    main()
