#!/usr/bin/env python3
"""Liquid Taskbar Previews patcher.

Caelestia's plugin API has no hook for the taskbar's hover previews, so this
script makes a few small, marked edits to the installed shell:

* copies shell/LiquidDock.qml into services/ (settings + the motion maths)
* Content.qml      - the dock preview's size follows LiquidDock.sizeBoost()
* ClipWrapper.qml  - the preview lifts off the bar by LiquidDock.gap
* ContentWindow.qml- its background lets go of the bar, plus a narrowing neck
* Regions.qml / Interactions.qml - the gap under a floating preview still
  counts as the preview, so moving the mouse up to it never closes it

With the plugin disabled every edit is inert (LiquidDock returns stock values).
Every change is wrapped in marker comments that store the original text
(base64), so `revert` restores the files byte for byte. The plugin runs
`apply` on every shell start, so updates are re-patched; if a snippet no
longer matches, every file goes back to stock instead of half-patched.

Usage:
    patch.py apply  <shell dir>  -> OK | PATCHED | FAILED[+RELOAD]: <reason>
    patch.py revert <shell dir>  -> REVERTED | NOTHING
    patch.py status <shell dir>  -> APPLIED | PARTIAL | MISSING
    patch.py watchdog <shell dir> -> OK | REVERTED | NOTHING  (run by systemd after an adapted patch)

The patch engine (markers, all-or-nothing, heal.py, watchdog) comes from
COCONAT10MEN's Caelestia plugins (MIT), see LICENSE.
"""

import base64
import os
import re
import sys
import tempfile

TAG = "liquid-taskbar-previews"
VERSION = "2"
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import heal  # noqa: E402  (self-repair when Caelestia changes a little)

try:
    import json as _json
    NAME = _json.load(open(os.path.join(HERE, "metadata.json"))).get("name") or TAG
except (OSError, ValueError):
    NAME = TAG
MANAGED = f"// {TAG}:managed"
CREATED = {
    "services/LiquidDock.qml": os.path.join(HERE, "shell", "LiquidDock.qml"),
}
BLOCK_RE = re.compile(
    r"^// " + TAG + r":begin[^\n]*\n.*?^// " + TAG + r":orig ([A-Za-z0-9+/=]*)\n// " + TAG + r":end\n",
    re.S | re.M,
)

NECK = '''        // The liquid neck that joins a lifting taskbar preview to the bar while
        // it lets go: full width at first, narrowing to nothing in the middle.
        BlobRect {
            id: liquidNeck

            readonly property Item wrap: panels.popoutsWrapper
            readonly property real liftT: panels.popoutsWrapper.liquidLiftT
            readonly property real lift: panels.popoutsWrapper.liquidLift
            readonly property bool onTop: panels.popoutsWrapper.activePanel?.position === "top"
            readonly property real neckW: LiquidDock.neckWidth(wrap.width, liftT)
            readonly property bool shown: popoutBg.shown && lift > 0.5 && neckW > 1 && wrap.height > 1

            visible: shown
            group: shown ? blobGroup : null
            x: wrap.x + panels.leftMargin + (wrap.width - neckW) / 2
            y: onTop ? wrap.y + panels.topMargin - lift - 4 : wrap.y + panels.topMargin + wrap.height - 4
            implicitWidth: Math.max(1, neckW)
            implicitHeight: lift + 8
            radius: Math.min(neckW / 2, Surface.panelRounding)
            deformScale: 0
        }
'''

# (file, exact original snippet, replacement). Snippets are whole lines.
OPS = [
    # Size: the dock preview is scaled per screen; text keeps its size unless asked.
    (
        "modules/bar/popouts/Content.qml",
        "        readonly property real scaleOffset: Math.max(minScale, (masterScale + elementOffset) * barScaleOffset)\n",
        "        readonly property real liquidBoost: QsServices.LiquidDock.sizeBoost(name, (QsWindow.window as QsWindow)?.screen?.width ?? 0)\n"
        "        readonly property real scaleOffset: Math.max(minScale, (masterScale + elementOffset) * barScaleOffset * liquidBoost)\n",
    ),
    (
        "modules/bar/popouts/Content.qml",
        "        readonly property real fontScale: Math.max(0.1, scaleOffset + (!isNaN(GlobalConfig.bar.fontScaleOffset) ? GlobalConfig.bar.fontScaleOffset : 0.0) + elementFontOffset)\n",
        "        readonly property real fontScale: Math.max(0.1, scaleOffset / (QsServices.LiquidDock.textGrows ? 1 : liquidBoost) + (!isNaN(GlobalConfig.bar.fontScaleOffset) ? GlobalConfig.bar.fontScaleOffset : 0.0) + elementFontOffset)\n",
    ),
    # Lift: how far off the bar the popout floats, following its own open animation.
    (
        "modules/bar/popouts/ClipWrapper.qml",
        "    property real offsetScale: content.isDetached || content.hasCurrent ? 0 : 1\n",
        "    property real offsetScale: content.isDetached || content.hasCurrent ? 0 : 1\n"
        "    readonly property real liquidLiftT: LiquidDock.liftProgress(content.currentName, isHorizontal, content.isDetached, offsetScale)\n"
        "    readonly property real liquidLift: LiquidDock.liftDistance(Config.border.smoothing) * liquidLiftT\n",
    ),
    (
        "modules/bar/popouts/ClipWrapper.qml",
        "    y: {\n"
        "        if (isLampActive && !isHorizontal)\n"
        "            return Math.round(targetY + (panelTop - targetY) * offsetScale);\n"
        "        return targetY;\n"
        "    }\n",
        "    y: {\n"
        "        if (isLampActive && !isHorizontal)\n"
        "            return Math.round(targetY + (panelTop - targetY) * offsetScale);\n"
        "        return targetY + (activePanel.position === \"top\" ? liquidLift : -liquidLift);\n"
        "    }\n",
    ),
    # Background: stop reaching into the bar as it lifts, so it can let go.
    (
        "modules/drawers/ContentWindow.qml",
        "                    return baseY - panels.popoutsWrapper.height * shift;\n",
        "                    return baseY - panels.popoutsWrapper.height * shift * (1 - panels.popoutsWrapper.liquidLiftT);\n",
    ),
    (
        "modules/drawers/ContentWindow.qml",
        "                    let h = panels.popoutsWrapper.height * (1 + shift);\n",
        "                    let h = panels.popoutsWrapper.height * (1 + shift * (1 - panels.popoutsWrapper.liquidLiftT));\n",
    ),
    (
        "modules/drawers/ContentWindow.qml",
        "    }\n"
        "    DrawerVisibilities {\n",
        NECK +
        "    }\n"
        "    DrawerVisibilities {\n",
    ),
    # Input: the gap under a floating preview belongs to the preview.
    (
        "modules/drawers/Regions.qml",
        "        panel: root.panels.popoutsWrapper\n"
        "        width: panel.width * (1 - root.panels.popoutsWrapper.offsetScale)\n",
        "        panel: root.panels.popoutsWrapper\n"
        "        width: panel.width * (1 - root.panels.popoutsWrapper.offsetScale)\n"
        "        y: panel.y + root.panels.topMargin - (panel.activePanel?.position === \"top\" ? root.panels.popoutsWrapper.liquidLift : 0)\n"
        "        height: panel.height + root.panels.popoutsWrapper.liquidLift\n",
    ),
    (
        "modules/drawers/Interactions.qml",
        "            return y > screen.height - panels.bottomMargin - panelHeight && (withinPanelWidth(panel, x, y) || abovePopoutItem(panel, x));\n",
        "            return y > screen.height - panels.bottomMargin - panelHeight - (panel === panels.popoutsWrapper ? panels.popoutsWrapper.liquidLift : 0) && (withinPanelWidth(panel, x, y) || abovePopoutItem(panel, x));\n",
    ),
]

def block(original: str, replacement: str) -> str:
    b64 = base64.b64encode(original.encode()).decode()
    return f"// {TAG}:begin v{VERSION}\n{replacement}// {TAG}:orig {b64}\n// {TAG}:end\n"


def strip(text: str) -> str:
    return BLOCK_RE.sub(lambda m: base64.b64decode(m.group(1)).decode(), text)


def read(path: str):
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except FileNotFoundError:
        return None


def write_atomic(path: str, text: str) -> None:
    mode = os.stat(path).st_mode & 0o7777 if os.path.exists(path) else 0o644
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path), prefix="." + os.path.basename(path) + ".")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(text)
        os.chmod(tmp, mode)
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


# Files older versions patched and this one no longer does.
RETIRED_FILES = []


def plan(shell: str):
    """Current, stock and patched text of every touched file."""
    files = sorted({op[0] for op in OPS} | {f for f in RETIRED_FILES if os.path.exists(os.path.join(shell, f))})
    current = {}
    for rel in files:
        text = read(os.path.join(shell, rel))
        if text is None:
            raise FileNotFoundError(rel)
        current[rel] = text
    stock = {rel: strip(text) for rel, text in current.items()}
    return current, stock


def patched(stock: dict):
    """(patched texts, files that needed adapting to this Caelestia)."""
    return heal.patch_ops(OPS, stock, block, TAG)


def created_state(shell: str):
    """[(dest, wanted text, current text or None, ours?)]"""
    res = []
    for rel, src in CREATED.items():
        with open(src, encoding="utf-8") as f:
            want = f.read()
        dest = os.path.join(shell, rel)
        cur = read(dest)
        res.append((dest, want, cur, cur is None or MANAGED in cur))
    return res


def remove_created(shell: str) -> bool:
    changed = False
    for dest, _want, cur, ours in created_state(shell):
        if cur is not None and ours:
            os.unlink(dest)
            changed = True
    return changed


def main() -> int:
    if len(sys.argv) != 3 or sys.argv[1] not in ("apply", "revert", "status", "watchdog"):
        print(__doc__.strip())
        return 2
    action, shell = sys.argv[1], sys.argv[2]
    heal.hold_shell_lock()  # other plugins patch at the same moment

    try:
        current, stock = plan(shell)
    except FileNotFoundError as e:
        print(f"FAILED: shell file missing: {e}")
        return 1

    def write_stock():
        cur, stk = plan(shell)
        for rel, text in stk.items():
            if text != cur[rel]:
                write_atomic(os.path.join(shell, rel), text)
        remove_created(shell)

    guard = heal.Guard(TAG, os.path.abspath(__file__), shell, NAME)
    if action == "watchdog":
        print(guard.watchdog(write_stock))
        return 0

    if action == "status":
        n = sum(len(BLOCK_RE.findall(t)) for t in current.values())
        made = all(cur is not None and ours for _d, _w, cur, ours in created_state(shell))
        print("APPLIED" if n == len(OPS) and made else ("MISSING" if n == 0 and not made else "PARTIAL"))
        return 0

    if action == "revert":
        changed = False
        for rel, text in stock.items():
            if text != current[rel]:
                write_atomic(os.path.join(shell, rel), text)
                changed = True
        changed = remove_created(shell) or changed
        print("REVERTED" if changed else "NOTHING")
        return 0

    # apply
    try:
        want, healed = patched(stock)
        if guard.refused(stock, healed):
            raise ValueError("adapting to this Caelestia failed before, so it stays off until a plugin update")
    except ValueError as e:
        # All-or-nothing: put everything back to stock so the shell stays sane.
        changed = False
        for rel, text in stock.items():
            if text != current[rel]:
                write_atomic(os.path.join(shell, rel), text)
                changed = True
        changed = remove_created(shell) or changed
        print(f"FAILED{'+RELOAD' if changed else ''}: {e}")
        return 1

    for dest, _w, cur, ours in created_state(shell):
        if cur is not None and not ours:
            print(f"FAILED: {dest} exists and is not ours; not touching it")
            return 1

    changed = False
    for dest, wanted, cur, _ours in created_state(shell):
        if cur != wanted:
            write_atomic(dest, wanted)
            changed = True
    touched = [rel for rel, text in want.items() if text != current[rel]]
    for rel in touched:
        write_atomic(os.path.join(shell, rel), want[rel])
        changed = True
    if changed:
        # Watch every file just patched: if Caelestia doesn't come back right, undo.
        guard.record(stock, touched or healed)
        print("PATCHED")
        return 0
    failed = guard.check(write_stock)
    if failed:
        print(failed)
        return 1
    print("OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
