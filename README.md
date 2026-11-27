<div align="center">

<img src="icon.svg" width="80" alt="Liquid Taskbar Previews icon" />

# Liquid Taskbar Previews

[![Caelestia KDE](https://img.shields.io/badge/Caelestia_KDE-2.7.6_tested-f1afff?style=for-the-badge&labelColor=1d1620)](https://github.com/caelestia-kde/caelestia)
[![KDE Plasma](https://img.shields.io/badge/Plasma_6-1D99F3?logo=kde&logoColor=white&style=for-the-badge&labelColor=1d1620)](https://kde.org/plasma-desktop)
[![Version](https://img.shields.io/badge/Version-1.0.1-f1afff?style=for-the-badge&labelColor=1d1620)](metadata.json)
[![License: MIT](https://img.shields.io/badge/License-MIT-f1afff?style=for-the-badge&labelColor=1d1620)](LICENSE)

</div>

A plugin for [Caelestia KDE](https://github.com/caelestia-kde/caelestia) that makes the
window previews you get when you hover an app on the taskbar **bigger**, and gives them a
**liquid animation**:

1. The preview rises out of the taskbar, joined to it by Caelestia's soft liquid curves.
2. As it finishes opening, the join narrows to a neck in the middle and **snaps**.
3. The preview **floats** just above the taskbar, its shadow moving with it.
4. When it closes, the same happens backwards: it drops, melts back into the bar and sinks away.

Moving between apps while a preview is open just glides it over.

Previews are sized **per screen**: +20% on small screens and +50% on big ones by default,
so they're not tiny on a 1440p monitor and not huge on a 768p one. Text keeps its size
unless you want it to grow too.

## Installation

**Requirements:** Caelestia KDE (tested on 2.7.6), `python3`

Paste this into Caelestia's *Settings → Plugins*:

```
https://github.com/NotchSucks/liquid-taskbar-previews
```

Or download the zip (green **Code** button → *Download ZIP*, or the
[latest release](https://github.com/NotchSucks/liquid-taskbar-previews/releases/latest)),
unzip it and double-click **Install** inside.

On first start the plugin hooks into the shell and restarts it once. Then hover an app on
the taskbar.

## Settings

*Settings → Plugins → Liquid Taskbar Previews → Settings*

| Setting | Default | What it does |
| --- | --- | --- |
| Liquid lift-off | on | Off = previews stay joined to the taskbar like stock Caelestia (the bigger size still applies) |
| How high it floats | 12 px | Gap between the taskbar and a floating preview. Never less than what it takes to come free of Caelestia's liquid join (about 18 px with default settings) |
| Bigger on small screens | 20 % | Extra size on screens narrower than the "big" width |
| Bigger on big screens | 50 % | Extra size on big screens |
| A screen counts as big from | 1920 px | Screen width where "big" starts |
| Text grows with the preview | off | On = titles get bigger along with the preview |

Changes apply as soon as you save them. Disabling the plugin brings back Caelestia's own
previews right away.

## Updating

It checks for new releases about once a day, and right away after Caelestia updates. When
one is out you get a notification: hit **Update** or **Skip this one**. There's also an
update badge on its row in *Settings → Plugins*. It never updates by itself, and right after
an update there's an **Undo**.

Don't want the checks?

```bash
mkdir -p ~/.local/state/caelestia/plugin-updates/liquid-taskbar-previews && touch ~/.local/state/caelestia/plugin-updates/liquid-taskbar-previews/off
```

## Uninstalling

```bash
python3 ~/.config/caelestia/plugins/liquid-taskbar-previews/patch.py revert ~/.config/quickshell/caelestia
```

Then remove the plugin in *Settings → Plugins* and restart the shell. Every file goes back
byte for byte to how Caelestia shipped it.

## Troubleshooting

| Problem | Fix |
| --- | --- |
| Nothing changed after installing | Wait a few seconds: the shell restarts once to hook in. Still nothing? `systemctl --user restart caelestia-shell` |
| "Caelestia changed in its last update" notification | A Caelestia update moved the code this hooks into; everything was put back to stock. Check for a plugin update |
| Want to see what it's doing | `caelestia shell -l` and look for `[liquid-taskbar-previews]` lines |

## How it works

- **The drawing is Caelestia's own.** Caelestia already draws the bar and every panel as one
  liquid surface (its `BlobGroup` shader), which is what makes a panel look joined to the
  bar. The plugin doesn't draw anything itself: it moves the preview off the bar as it
  finishes opening, stops its background reaching into the bar, and adds one narrowing
  "neck" shape between them. Caelestia's shader turns that into the stretch-and-snap. Its
  drop shadow covers the whole surface, so the shadow follows the preview throughout.
- **The motion follows Caelestia's own open/close animation**, so opening and closing are
  the same movement mirrored, at Caelestia's speed and easing.
- **Bigger previews** use Caelestia's own preview scale, multiplied per screen.
- **The gap counts as part of the preview**, so moving the mouse from the app up into the
  floating preview never closes it.
- **Hooks.** Caelestia's plugin API has no hook for taskbar previews, so on every shell start
  `patch.py` adds `services/LiquidDock.qml` and makes a few small edits in
  `bar/popouts/Content.qml`, `bar/popouts/ClipWrapper.qml`, `drawers/ContentWindow.qml`,
  `drawers/Regions.qml` and `drawers/Interactions.qml`. Every edit sits between
  `// liquid-taskbar-previews:begin` and `:end` markers that store the original text, so a
  revert restores the files byte for byte. All edits do nothing while the plugin is
  disabled.
- **Caelestia updates.** After an update it patches again and restarts the shell once. If
  an update changed that code, it adapts when that's clearly safe; otherwise every file goes
  back to stock (never half-patched) and it looks for a fixed version.

## Repository layout

```
main.qml           plugin entry: reads the settings, applies the patch, runs the updater
shell/LiquidDock.qml  the settings and motion maths patch.py installs into the shell
patch.py           idempotent, revertible shell patcher
heal.py            adapts the patch to small Caelestia changes, undoes it if anything breaks
restart-shell.sh   restarts the shell through its systemd service
updater/           update checks (always asks first) and the Update badge in Settings → Plugins
install.sh, Install.desktop   double-click installer for the zip download
metadata.json      plugin manifest and settings
```

## Credits

- [caelestia-kde](https://github.com/caelestia-kde/caelestia): the shell, its liquid surface and the plugin system this builds on
- [COCONAT10MEN](https://github.com/COCONAT10MEN): the patch engine, self-repair and updater, from his Caelestia plugins (MIT)
- [NotchSucks](https://github.com/NotchSucks): this plugin

## License

MIT, see [LICENSE](LICENSE).
