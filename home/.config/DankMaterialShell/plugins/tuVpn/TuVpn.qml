import QtQuick
import QtQuick.Layouts
import Quickshell
import Quickshell.Io
import qs.Common
import qs.Services
import qs.DCommon.Widgets
import qs.Modules.Plugins

PluginComponent {
    id: root

    Item {
        id: mullvad

        property string tunnelState: "checking"
        property string city: ""
        property bool lockedDown: false
        property bool signedOut: false
        property bool accountUnknown: false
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
                if (accountUnknown) return "Check account in Mullvad";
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
            const command = ["bash", "-o", "pipefail", "-c", "mullvad account get | awk '/^Not logged in on any account$/ {print 1}'"];
            Proc.runCommand("", command, (marker, code) => {
                checkingAccount = false;
                accountUnknown = code !== 0;
                signedOut = !accountUnknown && marker.trim().length > 0;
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

        Component.onDestruction: listener.running = false

        Process {
            id: listener
            running: true
            command: ["mullvad", "status", "--json", "listen"]
            stdout: SplitParser {
                onRead: line => {
                    try {
                        const event = JSON.parse(line);
                        mullvad.tunnelState = event.state;
                        mullvad.lockedDown = event.details?.locked_down === true;
                        mullvad.city = mullvad.connected ? event.details?.location?.city || "" : "";
                        if (mullvad.tunnelState === "disconnected") mullvad.refresh();
                    } catch (_) {
                        mullvad.tunnelState = "unknown";
                    }
                }
            }
            onExited: {
                mullvad.tunnelState = "offline";
                mullvad.lockedDown = false;
                mullvad.signedOut = false;
            }
        }
    }

    readonly property bool anyConnected: DMSNetworkService.connected || mullvad.connected
    readonly property string eduName: "eduVPN"
    readonly property bool eduConnected: DMSNetworkService.vpnActive.some(v => v.name === eduName && v.state === "activated")
    readonly property bool eduroam: DMSNetworkService.wifiConnected && DMSNetworkService.currentWifiSSID === "eduroam"
    readonly property bool shouldDisconnect: eduroam && eduConnected
    readonly property string helper: decodeURIComponent(Qt.resolvedUrl("control.py").toString().slice("file://".length))
    property var session: ({})
    property string pending: ""
    property string failure: ""
    readonly property bool busy: pending !== ""
    readonly property bool ready: session.connected === eduConnected && !!session.profile

    // DMS delivers connection events even while the menu is closed. No Wi-Fi scans.
    onShouldDisconnectChanged: {
        autoOff.retries = 2;
        if (shouldDisconnect) autoOff.restart();
        else autoOff.stop();
    }
    onEduConnectedChanged: {
        failure = "";
        refresh.restart();
    }
    Component.onCompleted: {
        if (shouldDisconnect) autoOff.restart();
    }
    Timer {
        id: autoOff
        property int retries: 2
        interval: retries === 2 ? 600 : 3000
        onTriggered: {
            if (!root.shouldDisconnect) return;
            if (root.busy) restart();
            else root.run("auto");
        }
    }
    Timer {
        id: refresh
        interval: 250
        onTriggered: {
            if (!root.busy) root.run("status");
        }
    }

    function run(action, mode) {
        if (busy) return;
        pending = action;
        if (action !== "status") failure = "";
        const command = ["python3", helper, action];
        if (mode) command.push(mode);
        Proc.runCommand("", command, stdout => {
            pending = "";
            let result;
            try {
                result = JSON.parse(stdout);
            } catch (_) {
                result = {error: "Could not read eduVPN status. Open the app to check."};
            }
            if (result.profile || action === "status") session = result;
            // A Wi-Fi event can arrive before NetworkManager updates its active AP.
            if (action === "auto" && shouldDisconnect && (result.connected || result.error) && autoOff.retries > 0) {
                autoOff.retries--;
                autoOff.restart();
                return;
            }
            if (action === "auto" && result.connected && !result.error)
                result.error = "Could not confirm eduroam. TU VPN is still active.";
            if (result.error) {
                failure = result.error;
                if (action !== "status") ToastService.showError("TU Dortmund VPN", failure);
            } else if (action !== "status") {
                failure = "";
            }
            if (action !== "status") {
                DMSNetworkService.getState();
                refresh.restart();
            }
        }, 0, 220000, root);
    }

    // eduVPN owns its temporary NetworkManager profile. Keep the old TU
    // connection out of the menu unless it needs to be disconnected.
    readonly property var otherProfiles: DMSNetworkService.profiles.filter(profile =>
        profile.name !== eduName && (profile.name !== "TU Dortmund Studierende" ||
        DMSNetworkService.activeUuids.includes(profile.uuid)))
    popoutWidth: 430
    popoutHeight: 420

    function openEduVpn() {
        Quickshell.execDetached(["eduvpn-gui"]);
    }

    pillRightClickAction: () => root.openEduVpn()
    horizontalBarPill: Component {
        DIcon {
            name: root.anyConnected ? "vpn_lock" : "vpn_key_off"
            color: root.anyConnected ? Theme.primary : Theme.widgetIconColor
            size: root.iconSize
        }
    }
    verticalBarPill: horizontalBarPill

    popoutContent: Component {
        PopoutComponent {
            id: popout
            property string expandedUuid: ""
            property string choice: ""
            readonly property string mode: choice || root.session.profile || "split-tunnel"
            readonly property bool switching: root.eduConnected && mode !== root.session.profile
            readonly property bool working: root.busy && root.pending !== "status"
            function openMullvad() {
                if (popout.closePopout) popout.closePopout();
                Quickshell.execDetached(["mullvad-vpn"]);
            }
            function reload() {
                choice = "";
                if (!root.busy) root.failure = "";
                root.run("status");
                mullvad.refresh();
            }
            Component.onCompleted: reload()
            Connections {
                target: popout.parentPopout
                function onShouldBeVisibleChanged() {
                    if (popout.parentPopout.shouldBeVisible) popout.reload();
                }
            }
            headerText: "VPN"
            headerActions: Component {
                DActionButton {
                    iconName: "settings"
                    tooltipText: "Manage VPN profiles"
                    onClicked: {
                        if (popout.closePopout) popout.closePopout();
                        PopoutService.openSettingsWithTab("network_vpn");
                    }
                }
            }

            DFlickable {
                width: parent.width
                height: Math.min(contentHeight, root.popoutHeight - popout.headerHeight)
                contentHeight: profilesColumn.implicitHeight
                clip: true

                Column {
                    id: profilesColumn
                    width: parent.width
                    spacing: Theme.spacingM

                    RowLayout {
                        width: parent.width
                        spacing: Theme.spacingM
                        DIcon {
                            name: root.eduConnected ? "vpn_lock" : "vpn_key_off"
                            color: root.eduConnected ? Theme.primary : Theme.surfaceVariantText
                            size: 26
                        }
                        Column {
                            Layout.fillWidth: true
                            spacing: Theme.spacingXS
                            StyledText {
                                text: "TU Dortmund"
                                font.pixelSize: Theme.fontSizeLarge
                                font.weight: Font.Medium
                                color: Theme.surfaceText
                            }
                            StyledText {
                                width: parent.width
                                text: {
                                    if (root.pending === "connect") return "Connecting…";
                                    if (root.pending === "switch") return "Reconnecting…";
                                    if (popout.working) return "Disconnecting…";
                                    if (!root.eduConnected) return root.eduroam ? "Paused on eduroam" : "Disconnected";
                                    if (!root.ready) return "Checking eduVPN…";
                                    return "Connected · " + root.session.protocol + " · " + (root.session.profile === "full" ? "Full" : "Split");
                                }
                                color: root.eduConnected ? Theme.primary : Theme.surfaceVariantText
                                wrapMode: Text.WordWrap
                            }
                        }
                        DButton {
                            text: "eduVPN"
                            tooltipText: "Open eduVPN"
                            iconName: "open_in_new"
                            backgroundColor: Theme.surfaceLight
                            textColor: Theme.surfaceText
                            enabled: !popout.working
                            onClicked: {
                                if (popout.closePopout) popout.closePopout();
                                root.openEduVpn();
                            }
                        }
                    }

                    DButtonGroup {
                        width: parent.width
                        fillWidth: true
                        model: ["Split tunnel", "Full tunnel"]
                        currentIndex: popout.mode === "full" ? 1 : 0
                        enabled: root.ready && !root.busy && !root.eduroam && root.session.modes.length === 2
                        onSelectionChanged: (index, selected) => {
                            if (selected) popout.choice = index === 1 ? "full" : "split-tunnel";
                        }
                    }

                    StyledText {
                        width: parent.width
                        text: {
                            if (root.eduroam) return "TU VPN disconnects automatically on eduroam.";
                            if (mullvad.lockedDown) return "Mullvad lockdown is blocking traffic.";
                            if (mullvad.inUse && !root.eduConnected) return "Disconnect Mullvad before using TU VPN.";
                            if (popout.mode === "full") return "All traffic goes through TU. Some services may stop working.";
                            return "Only TU traffic uses the VPN.";
                        }
                        color: popout.mode === "full" && !root.eduroam ? Theme.warning : Theme.surfaceVariantText
                        wrapMode: Text.WordWrap
                    }

                    RowLayout {
                        width: parent.width
                        spacing: Theme.spacingS
                        DButton {
                            Layout.fillWidth: true
                            visible: root.eduConnected
                            text: "Disconnect"
                            iconName: "link_off"
                            enabled: root.ready && !root.busy
                            backgroundColor: Theme.surfaceLight
                            textColor: Theme.surfaceText
                            onClicked: root.run("disconnect")
                        }
                        DButton {
                            Layout.fillWidth: true
                            visible: !root.eduConnected || popout.switching
                            text: popout.switching ? "Reconnect" : "Connect"
                            iconName: popout.switching ? "sync" : "vpn_key"
                            enabled: root.ready && !root.busy && !root.eduroam && !mullvad.inUse && root.session.modes.includes(popout.mode)
                            onClicked: root.run(popout.switching ? "switch" : "connect", popout.mode)
                        }
                    }

                    StyledText {
                        width: parent.width
                        visible: root.eduConnected && root.ready && !!root.session.expires
                        text: root.session.expires ? "Session expires " + Qt.formatDateTime(new Date(root.session.expires), "ddd, d MMM · HH:mm") : ""
                        color: Theme.surfaceVariantText
                        font.pixelSize: Theme.fontSizeSmall
                    }
                    StyledText {
                        width: parent.width
                        visible: text.length > 0
                        text: root.failure || DMSNetworkService.vpnError
                        color: Theme.error
                        wrapMode: Text.WordWrap
                    }

                    Rectangle {
                        width: parent.width
                        height: 1
                        color: Theme.outlineLight
                    }

                    RowLayout {
                        width: parent.width
                        spacing: Theme.spacingM
                        DIcon {
                            name: "shield"
                            color: mullvad.connected ? Theme.primary : Theme.surfaceVariantText
                            size: 26
                        }
                        Column {
                            Layout.fillWidth: true
                            spacing: Theme.spacingXS
                            StyledText {
                                text: "Mullvad"
                                font.pixelSize: Theme.fontSizeLarge
                                font.weight: Font.Medium
                                color: Theme.surfaceText
                            }
                            StyledText {
                                width: parent.width
                                text: root.eduConnected && mullvad.tunnelState === "disconnected" && !mullvad.signedOut && !mullvad.accountUnknown && !mullvad.lockedDown
                                    ? "Disconnect TU VPN first" : mullvad.label
                                color: mullvad.connected ? Theme.primary : Theme.surfaceVariantText
                                wrapMode: Text.WordWrap
                            }
                        }
                        DButton {
                            id: mullvadAction
                            readonly property bool offline: mullvad.tunnelState === "offline"
                            readonly property bool login: mullvad.tunnelState === "disconnected" && (mullvad.signedOut || mullvad.accountUnknown)
                            text: {
                                if (offline) return "Start service";
                                if (login) return mullvad.signedOut ? "Sign in" : "Open";
                                return mullvad.canDisconnect ? "Disconnect" : "Connect";
                            }
                            enabled: !mullvad.busy && (offline || login || mullvad.canDisconnect ||
                                (mullvad.tunnelState === "disconnected" && !mullvad.checkingAccount && !root.eduConnected && !root.busy))
                            tooltipText: !enabled && root.eduConnected ? "Disconnect TU VPN first" : ""
                            onClicked: {
                                if (login) popout.openMullvad();
                                else mullvad.perform(offline ? "start" : mullvad.canDisconnect ? "disconnect" : "connect");
                            }
                        }
                        DActionButton {
                            iconName: "open_in_new"
                            tooltipText: "Open Mullvad"
                            onClicked: popout.openMullvad()
                        }
                    }

                    Repeater {
                        model: root.otherProfiles
                        delegate: Rectangle {
                            id: profileCard
                            required property var modelData
                            readonly property bool active: DMSNetworkService.vpnStateForUuid(modelData.uuid) === "activated"
                            readonly property bool working: DMSNetworkService.isVpnConnectingUuid(modelData.uuid)
                            readonly property bool expanded: popout.expandedUuid === modelData.uuid
                            width: profilesColumn.width
                            height: profileContent.implicitHeight + Theme.spacingM * 2
                            radius: Theme.cornerRadius
                            color: active ? Theme.primaryPressed : Theme.surfaceLight
                            border.width: active ? 2 : 1
                            border.color: active ? Theme.primary : Theme.outlineLight

                            Column {
                                id: profileContent
                                x: Theme.spacingM
                                y: Theme.spacingM
                                width: parent.width - Theme.spacingM * 2
                                spacing: Theme.spacingM

                                RowLayout {
                                    width: parent.width
                                    spacing: Theme.spacingS
                                    DIcon {
                                        name: profileCard.active ? "vpn_lock" : "vpn_key_off"
                                        color: profileCard.active ? Theme.primary : Theme.surfaceText
                                        size: 24
                                    }
                                    Column {
                                        Layout.fillWidth: true
                                        StyledText {
                                            width: parent.width
                                            text: profileCard.modelData.name
                                            color: profileCard.active ? Theme.primary : Theme.surfaceText
                                            font.pixelSize: Theme.fontSizeMedium
                                            font.weight: Font.Medium
                                            elide: Text.ElideRight
                                        }
                                        StyledText {
                                            text: profileCard.working ? "Working…" : profileCard.active ? "Connected" : "Disconnected"
                                            color: profileCard.working ? Theme.warning : Theme.surfaceVariantText
                                            font.pixelSize: Theme.fontSizeSmall
                                        }
                                    }
                                    DActionButton {
                                        iconName: profileCard.expanded ? "expand_less" : "expand_more"
                                        onClicked: popout.expandedUuid = profileCard.expanded ? "" : profileCard.modelData.uuid
                                    }
                                }

                                Column {
                                    width: parent.width
                                    spacing: Theme.spacingS
                                    visible: profileCard.expanded
                                    StyledText {
                                        width: parent.width
                                        text: VPNService.getVpnTypeFromProfile(profileCard.modelData)
                                        color: Theme.surfaceText
                                        wrapMode: Text.WrapAnywhere
                                    }
                                    StyledText {
                                        width: parent.width
                                        text: "Manage this profile in VPN settings."
                                        color: Theme.surfaceVariantText
                                        font.pixelSize: Theme.fontSizeSmall
                                        wrapMode: Text.WordWrap
                                    }
                                }

                                DButton {
                                    width: parent.width
                                    text: profileCard.working ? "Working…" : profileCard.active ? "Disconnect" : "Connect"
                                    iconName: profileCard.active ? "link_off" : "vpn_key"
                                    enabled: !root.busy && !DMSNetworkService.isBusy
                                    onClicked: DMSNetworkService.toggle(profileCard.modelData.uuid)
                                }
                            }
                        }
                    }
                }
            }
        }
    }
}
