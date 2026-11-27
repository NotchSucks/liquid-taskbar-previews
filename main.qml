import QtQuick
import QtCore
import Quickshell
import Quickshell.Io
import Caelestia
import qs.services
import "updater"

// Liquid Taskbar Previews: bigger hover previews for taskbar apps, sized per
// screen, that rise out of the taskbar joined to it, then snap free and float.
// The drawing itself is Caelestia's own liquid surface (the one that joins
// every panel to the bar); this plugin only moves the preview off the bar and
// adds a narrowing neck while it lets go.
Scope {
    id: root

    readonly property string pluginId: "liquid-taskbar-previews"
    readonly property string pluginDir: decodeURIComponent(Qt.resolvedUrl(".").toString().replace(/^file:\/\//, "")).replace(/\/$/, "")

    // False only on the first start after install or a Caelestia update,
    // before patch.py has added the shell side; the shell restarts right after.
    readonly property bool shellReady: typeof LiquidDock !== "undefined"

    // Written by Settings -> Plugins -> this plugin. Saving there reloads the
    // plugin, so the values below are read fresh every time.
    Settings {
        id: settings

        category: "Plugin_" + root.pluginId
        property bool liquid: true
        property real floatGap: 12
        property real smallBoost: 20
        property real bigBoost: 50
        property real bigScreenWidth: 1920
        property bool textGrows: false
    }

    function push(): void {
        if (!root.shellReady)
            return;
        LiquidDock.liquid = settings.liquid;
        LiquidDock.floatGap = Number(settings.floatGap) || 12;
        LiquidDock.smallBoost = Number(settings.smallBoost);
        LiquidDock.bigBoost = Number(settings.bigBoost);
        LiquidDock.bigScreenWidth = Number(settings.bigScreenWidth) || 1920;
        LiquidDock.textGrows = settings.textGrows;
        LiquidDock.active = true;
    }

    Component.onCompleted: push()
    Component.onDestruction: {
        // Disabled or removed in Settings: back to Caelestia's own previews.
        if (root.shellReady)
            LiquidDock.active = false;
    }

    // ========================================================== patching

    // Restart the shell process (via its systemd service) instead of an
    // in-process reload, which can deadlock and does not restart plugins.
    function restartShell(): void {
        Quickshell.execDetached(["sh", root.pluginDir + "/restart-shell.sh", Quickshell.shellPath("shell.qml")]);
    }

    function handle(output: string): void {
        const result = output.trim();
        if (result === "PATCHED") {
            console.info("[" + root.pluginId + "] patched the shell, restarting it");
            root.restartShell();
        } else if (result === "OK") {
            console.info("[" + root.pluginId + "] patch already in place");
            root.push();
        } else {
            console.warn("[" + root.pluginId + "] " + result);
            Toaster.toast(qsTr("Liquid Taskbar Previews"), qsTr("Caelestia changed in its last update, so this is off for now. Checking for a fix..."), "warning");
            updater.checkNow();
            if (result.startsWith("FAILED+RELOAD"))
                root.restartShell();
        }
    }

    Process {
        running: true
        command: ["python3", "-I", root.pluginDir + "/patch.py", "apply", Quickshell.shellDir]
        stdout: StdioCollector {
            onStreamFinished: root.handle(text)
        }
    }

    // Opt-in updates: asks before changing anything (see updater/update.sh).
    Updater {
        id: updater

        pluginDir: root.pluginDir
    }
}
