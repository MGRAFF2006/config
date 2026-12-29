import QtQuick
import Quickshell
import Quickshell.Io
import qs.NetworkTest
import qs.Services
import qs.DCommon.Common as DC

ShellRoot {
    id: scene
    property var oldBar: null
    property var replacement: null
    Component { id: bar; NetworkDiagnostics {} }

    Component.onCompleted: {
        DC.Log.backend = Log;
        oldBar = bar.createObject(scene);
    }

    Process {
        running: true
        command: ["sh", "-c", 'while [ ! -d "$HOME/first" ]; do sleep 0.02; done']
        onExited: {
            scene.oldBar.destroy();
            scene.replacement = bar.createObject(scene);
        }
    }

    Connections {
        target: scene.replacement
        function onNetworkDataChanged() {
            const sample = scene.replacement.networkData;
            if (sample.sequence === undefined)
                return;
            if (sample.sequence === 2 && !scene.replacement.refreshing)
                console.log("NETWORK_REFRESH_PASS");
            else
                console.error("Network widget received stale sample", sample.sequence);
            Qt.quit();
        }
    }

    Timer {
        interval: 6000
        running: true
        onTriggered: Qt.quit()
    }
}
