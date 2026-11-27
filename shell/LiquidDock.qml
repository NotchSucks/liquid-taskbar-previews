pragma Singleton
// liquid-taskbar-previews:managed
// Installed into the shell by the Liquid Taskbar Previews plugin
// (https://github.com/NotchSucks/liquid-taskbar-previews) and removed by its
// revert. Inert while the plugin is not running: every function then returns
// the stock value, so disabling the plugin gives back Caelestia's own previews.

import QtQuick
import Quickshell

Singleton {
    id: root

    // Set by the plugin while it is loaded.
    property bool active: false

    // The plugin's settings (Settings -> Plugins -> Liquid Taskbar Previews).
    property bool liquid: true
    property real smallBoost: 20       // % bigger on small screens
    property real bigBoost: 50         // % bigger on big screens
    property real bigScreenWidth: 1920 // a screen this wide or wider counts as big
    property real floatGap: 12         // px between the taskbar and a floating preview
    property bool textGrows: false

    /// The gap the user asked for (0 = stock, previews stay joined to the bar).
    readonly property real gap: root.active && root.liquid ? Math.max(0, root.floatGap) : 0

    /// How far a preview actually moves off the bar. Caelestia's liquid surface
    /// keeps two shapes fused while they are closer than about 0.6x its
    /// smoothing (20 px by default), and the gap opens almost all at once just
    /// past that, which is the snap. So the lift never stops short of 0.9x the
    /// smoothing, or the preview would only ever look stuck to the bar.
    function liftDistance(smoothing: real): real {
        if (root.gap <= 0)
            return 0;
        return Math.max(root.gap, 0.9 * Math.max(0, smoothing));
    }

    function smooth(e0: real, e1: real, x: real): real {
        const t = Math.max(0, Math.min(1, (x - e0) / (e1 - e0)));
        return t * t * (3 - 2 * t);
    }

    /// Size multiplier for a bar popout on a screen of the given width.
    function sizeBoost(name: string, screenWidth: real): real {
        if (!root.active || name !== "dockhover")
            return 1;
        return 1 + Math.max(-50, (screenWidth >= root.bigScreenWidth ? root.bigBoost : root.smallBoost)) / 100;
    }

    /// 0 while the preview is still joined to the bar, 1 once it floats.
    /// Follows the popout's own open/close animation (offsetScale 1 = closed,
    /// 0 = open), so opening and closing are the same motion mirrored: it comes
    /// out of the bar joined to it, then lets go; when closing it drops back,
    /// joins the bar again and sinks into it.
    function liftProgress(name: string, horizontal: bool, detached: bool, offsetScale: real): real {
        if (root.gap <= 0 || name !== "dockhover" || !horizontal || detached)
            return 0;
        return root.smooth(0.45, 1.0, 1 - offsetScale);
    }

    /// Width of the liquid neck between the bar and a lifting preview: the full
    /// width at first, narrowing to nothing in the middle, where it snaps.
    function neckWidth(width: real, t: real): real {
        return width * (1 - root.smooth(0.0, 0.8, t));
    }
}
