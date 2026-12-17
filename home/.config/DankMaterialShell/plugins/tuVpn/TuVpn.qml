import QtQuick
import QtQuick.Layouts
import Quickshell
import qs.Common
import qs.Services
import qs.Widgets
import qs.Modules.Plugins

PluginComponent {
    id: root

    Ref { service: DMSNetworkService }

    readonly property string eduName: "eduVPN"
    readonly property bool eduConnected: DMSNetworkService.activeNames.includes(eduName)
    // eduVPN owns its temporary NetworkManager profile. Keep the old TU
    // connection out of the menu unless it needs to be disconnected.
    readonly property var otherProfiles: DMSNetworkService.profiles.filter(profile =>
        profile.name !== eduName && (profile.name !== "TU Dortmund Studierende" ||
        DMSNetworkService.activeUuids.includes(profile.uuid)))
    popoutWidth: 480
    popoutHeight: otherProfiles.length || DMSNetworkService.vpnError ? 430 : 210

    function openEduVpn() {
        Quickshell.execDetached(["eduvpn-gui"]);
    }

    pillRightClickAction: () => root.openEduVpn()
    horizontalBarPill: Component {
        DankIcon {
            name: DMSNetworkService.connected ? "vpn_lock" : "vpn_key_off"
            color: DMSNetworkService.connected ? Theme.primary : Theme.widgetIconColor
            size: root.iconSize
        }
    }
    verticalBarPill: horizontalBarPill

    popoutContent: Component {
        PopoutComponent {
            id: popout
            property string expandedUuid: ""
            headerText: "VPN"
            detailsText: DMSNetworkService.connected ? "Active: " + DMSNetworkService.activeNames.join(", ") : "No active VPN"
            showCloseButton: true
            headerActions: Component {
                DankActionButton {
                    iconName: "settings"
                    onClicked: {
                        if (popout.closePopout) popout.closePopout();
                        PopoutService.openSettingsWithTab("network_vpn");
                    }
                }
            }

            DankFlickable {
                width: parent.width
                height: root.popoutHeight - popout.headerHeight - popout.detailsHeight - Theme.spacingM
                contentHeight: profilesColumn.implicitHeight
                clip: true

                Column {
                    id: profilesColumn
                    width: parent.width
                    spacing: Theme.spacingM

                    StyledText {
                        width: parent.width
                        visible: text.length > 0
                        text: DMSNetworkService.vpnError
                        color: Theme.error
                        wrapMode: Text.WordWrap
                    }

                    DankButton {
                        width: parent.width
                        text: root.eduConnected ? "Manage eduVPN" : "Open eduVPN"
                        iconName: root.eduConnected ? "vpn_lock" : "vpn_key"
                        onClicked: {
                            if (popout.closePopout) popout.closePopout();
                            root.openEduVpn();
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
                                    DankIcon {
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
                                    DankActionButton {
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

                                DankButton {
                                    width: parent.width
                                    text: profileCard.working ? "Working…" : profileCard.active ? "Disconnect" : "Connect"
                                    iconName: profileCard.active ? "link_off" : "vpn_key"
                                    enabled: !DMSNetworkService.isBusy
                                    onClicked: DMSNetworkService.toggle(profileCard.modelData.uuid)
                                }
                            }
                        }
                    }

                    DankButton {
                        width: parent.width
                        text: "Manage & import profiles"
                        iconName: "settings"
                        backgroundColor: Theme.surfaceLight
                        textColor: Theme.surfaceText
                        onClicked: {
                            if (popout.closePopout) popout.closePopout();
                            PopoutService.openSettingsWithTab("network_vpn");
                        }
                    }
                }
            }
        }
    }
}
