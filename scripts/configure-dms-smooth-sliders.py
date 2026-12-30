#!/usr/bin/env python3
"""Stage guarded DMS UI refinements: calendar layout, text bounds and face unlock on the lock screen."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import tempfile
import sys

ROOT = Path(__file__).resolve().parents[1]
GUARDED = ROOT / "home/.config/DankMaterialShell/shell-patches/guarded"


# Each supported DMS version has its own reviewed patches and source hashes.
VERSION_PATCHES = {
    "v2.1.2": (GUARDED / "launcher-text-bounds-2.1.patch", GUARDED / "clipboard-history-text-bounds-2.1.patch",
               GUARDED / "howdy-lock-2.1.patch"),
    # 2.2 keeps launcher text inside its rows itself.
    "v2.2.1": (GUARDED / "clipboard-history-text-bounds-2.2.patch", GUARDED / "howdy-lock-2.2.patch",
               GUARDED / "calendar-extra-events-2.2.patch"),
}
VERSION_FILES = {
    "v2.1.2": {
        Path("Modules/Lock/Pam.qml"): "8af68f3011e5ddd4a369a6a9da82b2ea03e1ffb93f9e39e81ce2f08fbdd8ae50",
        Path("Modals/Clipboard/ClipboardEntry.qml"): "1afbf598bc440460098df744a89874aa0f93d18e3e1b89151cd4880bbad11433",
        Path("Modals/DLauncherV2/TileItem.qml"): "6679c676251188b12e93b513738f0ed450348445b1f456f81d3a775f31e772d7",
        Path("Modals/DLauncherV2/Components/LauncherRow.qml"): "b0cc430c1a42ce99e100a2a34be1febacdbf144209aab7265204de752ad22247",
        Path("Modals/DLauncherV2/Components/LauncherTile.qml"): "6d7ae180d3a092df5f29337bd7a7677cff464df5f26ddaed955600b28e37e03e",
    },
    "v2.2.1": {
        Path("DCommon/Widgets/DMonthGrid.qml"): "1d44c2af569cdbfbb304069aaecdf3300864fd1aee6e16ee7d56287729419460",
        Path("Modules/Lock/Pam.qml"): "9eda496a85ce22a4bcd9affd2049ce3d61138eb39e508bced7f00f0c5c751b75",
        Path("Modals/Clipboard/ClipboardEntry.qml"): "f3dc372fd897b37bd0d118a0218a60b66f4afdc0a241a8574cef26375a72529f",
    },
}


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def patch_digest(version):
    return hashlib.sha256(b"".join(bytes.fromhex(digest(path)) for path in VERSION_PATCHES[version])).hexdigest()


def patched_files(root, version):
    return {str(path): digest(root / path) for path in VERSION_FILES[version]}


def stage_intact(root, manifest):
    return manifest.get("files_sha256") == patched_files(root, manifest["version"])


def tree_digest(root):
    result = hashlib.sha256()
    for path in sorted(root.rglob("*")):
        if path.is_file():
            result.update(str(path.relative_to(root)).encode() + b"\0")
            result.update(bytes.fromhex(digest(path)))
    return result.hexdigest()


def stage(source, output):
    # dms.path points at our staged UI after activation. Reapply from its
    # recorded pristine source rather than patching the override twice.
    if (source / "smooth-sliders.json").is_file():
        previous = json.loads((source / "smooth-sliders.json").read_text())
        original = Path(previous["source"])
        if not original.exists():
            # /run is cleared on reboot. An unchanged, verified stage remains
            # reusable without its now-absent extraction directory.
            if previous["version"] in VERSION_PATCHES and previous["patch_sha256"] == patch_digest(previous["version"]) and previous.get("dms_binary_sha256") == digest(Path(shutil.which("dms"))) and stage_intact(source, previous):
                return source
            raise ValueError("Pristine source is unavailable and the staged UI no longer matches. Launch built-in DMS, then stage again.")
        source = original
    version = (source / "VERSION").read_text().strip()
    if version not in VERSION_FILES or patched_files(source, version) != {str(path): value for path, value in VERSION_FILES[version].items()}:
        raise ValueError("DMS version/UI differs from the reviewed source; review and update the patches before staging.")
    source_hash, patch_hash = tree_digest(source), patch_digest(version)
    target = output / (version + "-" + source_hash[:12] + "-" + patch_hash[:8])
    if target.exists():
        manifest = json.loads((target / "smooth-sliders.json").read_text())
        if manifest["source_sha256"] != source_hash or manifest["patch_sha256"] != patch_hash or not stage_intact(target, manifest):
            raise ValueError("Existing UI override was modified; preserve it and use a separate output directory.")
        binary_hash = digest(Path(shutil.which("dms")))
        if manifest.get("dms_binary_sha256") != binary_hash:
            # Explicit re-staging has just verified the current pristine UI.
            # A binary-only rebuild may keep the same source/target directory.
            manifest["dms_binary_sha256"] = binary_hash
            (target / "smooth-sliders.json").write_text(json.dumps(manifest, indent=2) + "\n")
        return target
    output.mkdir(parents=True, exist_ok=True)
    temporary = Path(tempfile.mkdtemp(prefix=".smooth-sliders-", dir=output))
    try:
        shutil.copytree(source, temporary, dirs_exist_ok=True)
        for directory in [temporary, *(path for path in temporary.rglob("*") if path.is_dir())]:
            directory.chmod(directory.stat().st_mode | 0o700)
        for path in VERSION_FILES[version]:
            (temporary / path).chmod(0o644)
        for patch in VERSION_PATCHES[version]:
            subprocess.run(["patch", "--dry-run", "--batch", "-p1", "-d", str(temporary), "-i", str(patch)], check=True, capture_output=True, text=True)
            subprocess.run(["patch", "--batch", "-p1", "-d", str(temporary), "-i", str(patch)], check=True, capture_output=True, text=True)
        manifest = {
            "version": version, "source": str(source), "source_sha256": source_hash,
            "patch_sha256": patch_hash, "files_sha256": patched_files(temporary, version),
            "dms_binary_sha256": digest(Path(shutil.which("dms"))),
        }
        (temporary / "smooth-sliders.json").write_text(json.dumps(manifest, indent=2) + "\n")
        os.replace(temporary, target)
    finally:
        if temporary.exists():
            shutil.rmtree(temporary)
    return target


def launch(output):
    active = output / "active.json"
    candidate = None
    if active.exists():
        try:
            target = Path(json.loads(active.read_text())["target"])
            manifest = json.loads((target / "smooth-sliders.json").read_text())
            version = subprocess.check_output(["dms", "version"], text=True).strip()
            match = re.search(r"v\d+\.\d+\.\d+(?:[-+][\w.-]+)?", version)
            if match and match[0] == manifest["version"] and manifest["version"] in VERSION_PATCHES and manifest["patch_sha256"] == patch_digest(manifest["version"]) and digest(Path(shutil.which("dms"))) == manifest.get("dms_binary_sha256") and stage_intact(target, manifest):
                candidate = target
        except (OSError, ValueError, KeyError, TypeError, subprocess.CalledProcessError) as error:
            print(f"Cannot validate DMS UI override: {error}", file=sys.stderr)
        if candidate is None:
            print("DMS changed or the UI override is unavailable; using the built-in UI. Re-run configure-dms-smooth-sliders.py --apply after reviewing the updated source.", file=sys.stderr, flush=True)
    else:
        print("No DMS UI override staged; using the built-in DMS UI.", file=sys.stderr, flush=True)
    if candidate is not None:
        print(f"Launching reviewed DMS UI: {candidate}", flush=True)
        os.execvp("dms", ["dms", "-c", str(candidate), "run", "-d"])
    os.execvp("dms", ["dms", "run", "-d"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-dir", type=Path, help="Defaults to the running DMS's extracted UI")
    parser.add_argument("--output", type=Path, default=Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local/share")) / "dms-ui-overrides")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--apply", action="store_true", help="Stage the override without changing the running shell")
    mode.add_argument("--launch", action="store_true", help="Launch the compatible override, falling back to the built-in UI after updates")
    args = parser.parse_args()
    if args.launch:
        launch(args.output)
        return
    runtime = Path(os.environ.get("XDG_RUNTIME_DIR", f"/run/user/{os.getuid()}"))
    source = args.source_dir or Path((runtime / "dms.path").read_text().strip())
    source = source.resolve(strict=True)
    if not args.apply:
        print(f"Source: {source}\nOutput: {args.output}\nUse --apply to stage. This does not restart the running shell.")
        return
    target = stage(source, args.output)
    args.output.mkdir(parents=True, exist_ok=True)
    pointer = args.output / "active.json"
    fd, temporary = tempfile.mkstemp(prefix=".active-", dir=args.output)
    with os.fdopen(fd, "w") as stream:
        json.dump({"target": str(target)}, stream)
        stream.write("\n")
    os.replace(temporary, pointer)
    print(f"Staged: {target}")
    print("Launch: " + shlex.join(["dms", "-c", str(target), "run", "-d"]))
    print("Updates require re-staging from the current built-in UI; changed source versions fail closed.")


if __name__ == "__main__":
    main()
