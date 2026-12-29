#!/usr/bin/env python3
"""Exercise a bar reload during an in-flight network poll in a private DMS session."""

import importlib.util
from pathlib import Path
import shutil
import tempfile


def main():
    scripts = Path(__file__).resolve().parent
    spec = importlib.util.spec_from_file_location("launcher_check", scripts / "check-dms-launcher-text.py")
    helpers = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(helpers)
    with tempfile.TemporaryDirectory(prefix="dms-network-refresh-") as directory:
        work = Path(directory)
        ui = work / "ui"
        shutil.copytree(helpers.running_ui_source(), ui)
        ui.chmod(0o700)
        plugin = scripts.parent / "home/.config/DankMaterialShell/plugins/networkDiagnostics"
        shutil.copytree(plugin, ui / "NetworkTest")
        home = work / "home"
        probe = home / ".local/bin/dms-network-status"
        probe.parent.mkdir(parents=True)
        # Release the old result only once the replacement's command is running.
        probe.write_text("""#!/bin/sh
if mkdir "$HOME/first" 2>/dev/null; then
    while [ ! -e "$HOME/second" ]; do sleep 0.02; done
    echo '{"connected":false,"sequence":1}'
else
    touch "$HOME/second"
    sleep 0.5
    echo '{"connected":false,"sequence":2}'
fi
""")
        probe.chmod(0o700)
        logs = helpers.run_isolated(work, ui, "network-refresh.qml", {"HOME": str(home)})
        assert "NETWORK_REFRESH_PASS" in logs and "Invalid write to global property" not in logs, logs
        print("PASS: replacement network widget receives only its own sample after the previous bar is destroyed")


if __name__ == "__main__":
    main()
