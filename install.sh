#!/usr/bin/env bash
# Install Liquid Taskbar Previews into Caelestia.
# Double-click "Install" in this folder, or run ./install.sh.
# Same as pasting the GitHub link into Settings -> Plugins.
set -uo pipefail
cd "$(dirname "$(readlink -f "$0")")"
ID=liquid-taskbar-previews
CONFIG=${XDG_CONFIG_HOME:-$HOME/.config}
SHELL_DIR="$CONFIG/quickshell/caelestia"
DEST="$CONFIG/caelestia/plugins/$ID"
FROM_LAUNCHER=0; [ "${1:-}" = "--from-launcher" ] && FROM_LAUNCHER=1
finish() { [ "$FROM_LAUNCHER" = 1 ] && { printf '\nPress Enter to close this window.'; read -r _ || true; }; exit "$1"; }

echo "Liquid Taskbar Previews - installer"
if [ ! -f "$SHELL_DIR/shell.qml" ]; then
    echo "Caelestia KDE was not found ($SHELL_DIR). Install Caelestia first."; finish 1
fi
command -v python3 >/dev/null || { echo "python3 is needed (sudo pacman -S python)."; finish 1; }

if [ "$(readlink -f .)" != "$(readlink -f "$DEST" 2>/dev/null)" ]; then
    mkdir -p "$(dirname "$DEST")"
    rm -rf "$DEST.new" && mkdir -p "$DEST.new" && cp -a . "$DEST.new"/ || { echo "Could not copy the plugin."; finish 1; }
    rm -rf "$DEST" && mv "$DEST.new" "$DEST"
fi
echo "Installed to $DEST"
echo "Restarting the shell (it restarts once more by itself to hook in)..."
sh "$DEST/restart-shell.sh" "$SHELL_DIR/shell.qml" >/dev/null 2>&1 &
echo "Done. Hover an app on the taskbar to see it. Settings: Settings -> Plugins -> Liquid Taskbar Previews."
finish 0
