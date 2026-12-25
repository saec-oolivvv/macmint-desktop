<div align="center">

<img src="package/usr/share/icons/hicolor/256x256/apps/macmint-logo.png" width="96" alt="">

# MacMint

**Give Linux Mint Cinnamon the look and workflow of a Mac.**

[![Latest release](https://img.shields.io/github/v/release/saec-oolivvv/macmint-desktop)](https://github.com/saec-oolivvv/macmint-desktop/releases/latest)
[![Tests](https://github.com/saec-oolivvv/macmint-desktop/actions/workflows/ci.yml/badge.svg)](https://github.com/saec-oolivvv/macmint-desktop/actions/workflows/ci.yml)
[![License: GPL-3.0](https://img.shields.io/badge/license-GPL--3.0-blue)](LICENSE)

[Français](README.fr.md) · [Install](#install) · [Shortcuts](#keyboard-shortcuts) · [Go back](#go-back-to-your-original-desktop) · [Questions](#questions)

</div>

![A Mac-style desktop on Linux Mint: global menu bar, window buttons on the left and Dock](docs/desktop.png)

MacMint is one package that turns the Cinnamon desktop of Linux Mint into a desktop that works like a Mac: menu bar at the top, Dock at the bottom, Mac keyboard shortcuts and trackpad gestures. It is free software, and **one click brings your original desktop back**.

**It is for you if** you have an older Mac that Apple no longer updates and want to keep using it with Linux, or if you move between a Mac and a PC and want the same habits on both.

**It is not** a Linux distribution, a copy of macOS or a way to run Mac apps. Your Linux Mint, your apps and your files stay as they are.

## What you get

| | |
| --- | --- |
| **Global menu bar** | The menus of the active app move to the top of the screen |
| **Dock** | Your main apps at the bottom, with zoom on hover |
| **Search** (Cmd+Space) | Apps, files, calculator and web, in one field |
| **Launchpad** | All your apps on a full-screen grid |
| **Control centre** | Wi-Fi, Bluetooth, volume, brightness, dark mode, do not disturb, night light |
| **Mission Control** | Every window at a glance: top-left corner of the screen, or Ctrl+Up |
| **Mac shortcuts** | Cmd+C, Cmd+V, Cmd+Q, Cmd+Tab… on any keyboard layout, AZERTY included |
| **Trackpad gestures** | Three or four fingers to change space, open Mission Control or Launchpad |
| **App spaces** | A maximised app gets its own space, next to the desktop it came from |
| **Apps back at login** | After a restart, your apps reopen where they were, on the same desktop |
| **Light and dark themes** | Windows, icons, cursors, Dock and wallpaper change together |
| **Automatic updates** | Signed, once a day, can be turned off |

The interface is in English and in French, and follows the language of your system.

| Search | Launchpad | Dark mode |
| --- | --- | --- |
| ![Search window with an app and a file](docs/search.png) | ![Full-screen app grid](docs/launchpad.png) | ![Desktop in dark mode](docs/dark.png) |

## Install

**You need** Linux Mint with the **Cinnamon** desktop, version 5.4 or later (Linux Mint 21 or newer), in the default X11 session.

1. Download `macmint-desktop_…_all.deb` from the [latest release](https://github.com/saec-oolivvv/macmint-desktop/releases/latest).
2. Open a terminal in the download folder and install it:
   ```bash
   sudo apt install ./macmint-desktop_*_all.deb
   ```
3. Open **MacMint** from the menu and click **Turn MacMint on**.
4. Log out and back in, so that every app uses the top bar.

Installing the package changes nothing on your desktop until you turn MacMint on. Each user of the computer chooses for themselves.

<img src="docs/settings.png" alt="The MacMint window, with one switch per feature" width="720">

## Go back to your original desktop

Open **MacMint** and click **Restore my original Mint**. MacMint saved every setting before changing it, and puts each one back.

To remove it completely:

```bash
macmint-desktop --revert
sudo apt remove macmint-desktop
```

## Keyboard shortcuts

**Cmd** is the Windows key on a PC keyboard, **Option** is Alt.

| Keys | Action |
| --- | --- |
| Cmd + C, V, X, Z, A, S, F, T, W, N… | Same as on a Mac |
| Cmd + Space | Search |
| Cmd + Tab | Switch app |
| Cmd + Q, H, M | Quit, hide, minimise |
| Cmd + ← → ↑ ↓ | Start or end of the line, top or bottom of the document |
| Option + ← → | One word at a time |
| Cmd + Backspace | Delete to the start of the line, or move to the trash in Files |
| Ctrl + ← → | Previous or next space |
| Ctrl + ↑ | Mission Control |
| Cmd + Shift + 3, 4, 5 | Capture the screen, an area, or show the options |
| Cmd + Ctrl + Q | Lock the screen |
| Cmd + Ctrl + F | Zoom the window |
| Cmd + Option + Esc | Force an app to quit |
| **Ctrl + Alt + Shift + Esc** | **Emergency: gives the original keyboard back** |

In a terminal, Cmd+C copies and Ctrl+C still interrupts. In virtual machines and remote desktops, keys are passed on unchanged.

## Trackpad gestures

| Three or four fingers | Action |
| --- | --- |
| Left or right | Change space |
| Up | Mission Control |
| Down | Windows of the current space |
| Pinch | Launchpad |
| Spread | Show the desktop |

## Updates

MacMint looks for a new version on GitHub once a day and installs it. Every package is **signed by SAEC**: the signature is checked with a key that came with your installation, before the file is even opened. A package that is modified, unsigned, older than yours or meant for another program is refused. No information about you or your computer is sent.

The new version is used the next time you log in. To check right away or to turn updates off, open **MacMint**. From a terminal: `macmint-desktop --update`.

Versions before 1.2.0 did not update themselves: install the latest package once by hand.

## Is it safe?

- **Settings**: MacMint works on your own user account and keeps a copy of everything it changes in `~/.local/share/macmint`.
- **Keyboard service**: changing shortcuts everywhere needs a small system service, `macmint-keys`. It has to see key presses to translate them. It stores nothing and sends nothing. It runs as administrator but locked in: no network, no access to your files, and it only serves the person sitting at the computer. It stays idle when MacMint is off. The code is short: [`keyd.py`](package/usr/lib/macmint-desktop/keyd.py) and [`keymap.py`](package/usr/lib/macmint-desktop/keymap.py).
- **No tracking**: there are no statistics, no account and no advertising.

Found a security problem? See [SECURITY.md](SECURITY.md).

## Questions

**An app still shows its menus in its own window.** Apps opened before MacMint was turned on keep their menus until they are restarted. Some apps never publish their menus: they keep them in the window and work normally.

**Does it work with GNOME, KDE, XFCE or Wayland?** No, only with Cinnamon on X11.

**I already use Toshy, Kinto, keyd or another remapping tool.** MacMint notices it and leaves its own shortcuts off, so that the two do not clash.

**Is it slower?** Two things are added in the background: the Dock and the keyboard service. The rest are Cinnamon applets and themes.

**Do my documents come back after a restart?** The apps do, at their place. Whether they reopen the last document is up to each app: browsers usually offer it in their own settings, and Files opens on your home folder. Save your work before you restart. MacMint only keeps the names of the apps and the positions of their windows, in your own folder.

**Can I keep only some parts?** The global menu, the shortcuts, the app spaces, the reopening of apps and the automatic hiding of the Dock each have a switch in the MacMint window.

## Build it yourself

```bash
git clone https://github.com/saec-oolivvv/macmint-desktop
cd macmint-desktop
./build.sh
```

You need `git`, `dpkg-dev` and `xz-utils`. The theme, icons and cursors are downloaded at a fixed version. To help or to add a language, see [CONTRIBUTING.md](CONTRIBUTING.md).

## Made by SAEC

[SAEC](https://saec.me) is a software studio: custom web apps, CRM and ERP, security and performance. We also make [MintMail](https://github.com/saec-oolivvv/mintmail), a mail client for Linux.

## Credits and licence

GPL-3.0. The theme, icons and cursors come from [WhiteSur](https://github.com/vinceliuice/WhiteSur-gtk-theme) by Vince Liuice (GPL-3.0). The Dock is [Plank](https://launchpad.net/plank).

This project is not affiliated with or endorsed by Apple Inc. or Linux Mint. Mac, macOS, Spotlight, Launchpad and Mission Control are trademarks of Apple Inc.
