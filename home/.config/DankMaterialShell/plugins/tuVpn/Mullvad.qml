import QtQuick
import Quickshell.Io
import qs.Common
import qs.Services

Item {
    id: root

    property string tunnelState: "checking"
    property string city: ""
    property bool lockedDown: false
    property bool signedOut: false
    property bool checkingAccount: false
    property bool busy: false
    readonly property bool connected: tunnelState === "connected"
    readonly property bool canDisconnect: connected || tunnelState === "connecting" || tunnelState === "error"
    readonly property bool inUse: canDisconnect || busy || tunnelState === "disconnecting" || lockedDown
    readonly property string label: {
        switch (tunnelState) {
        case "offline": return "Service stopped";
        case "connected": return city ? "Connected · " + city : "Connected";
        case "connecting": return "Connecting…";
        case "disconnecting": return "Disconnecting…";
        case "error": return "Connection error · Check Mullvad";
        case "disconnected":
            if (lockedDown) return "Disconnected · Lockdown on";
            if (signedOut) return "Signed out";
            return checkingAccount ? "Checking account…" : "Disconnected";
        default: return "Checking Mullvad…";
        }
    }

    function refresh() {
        if (!listener.running) {
            listener.running = true;
            return;
        }
        if (tunnelState !== "disconnected" || checkingAccount) return;
        checkingAccount = true;
        // Keep account details out of QML.
        Proc.runCommand("", ["sh", "-c", "mullvad account get | grep -Fx 'Not logged in on any account'"], marker => {
            checkingAccount = false;
            signedOut = marker.trim().length > 0;
        }, 0, 10000, root);
    }

    function perform(action) {
        if (busy) return;
        busy = true;
        const command = action === "start" ? ["systemctl", "start", "mullvad-daemon.service"] : ["mullvad", action, "--wait"];
        Proc.runCommand("", command, (_, code) => {
            busy = false;
            if (code !== 0) ToastService.showError("Mullvad", "Could not " + action + ". Check the Mullvad app.");
            refresh();
        }, 0, 45000, root);
    }

    Process {
        id: listener
        running: true
        command: ["mullvad", "status", "--json", "listen"]
        stdout: SplitParser {
            onRead: line => {
                try {
                    const event = JSON.parse(line);
                    root.tunnelState = event.state;
                    root.lockedDown = event.details?.locked_down === true;
                    root.city = root.connected ? event.details?.location?.city || "" : "";
                    if (root.tunnelState === "disconnected") root.refresh();
                } catch (_) {
                    root.tunnelState = "unknown";
                }
            }
        }
        onExited: {
            root.tunnelState = "offline";
            root.lockedDown = false;
            root.signedOut = false;
        }
    }
}
