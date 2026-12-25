# MacMint

**Give Linux Mint Cinnamon the look and workflow of a Mac.** A good way to keep an older Mac useful once Apple stops updating it.

![Global menu and Dock](docs/global-menu.png)

| Launchpad | Spotlight |
| --- | --- |
| ![Launchpad](docs/launchpad.png) | ![Spotlight](docs/spotlight.png) |

## What you get

- **Global menu bar**: the menus of the active GTK or Qt app move to the top bar
- **Dock** with zoom (Plank)
- **Spotlight-style search**: apps, files, calculator, web
- **Launchpad**: full-screen app grid
- **Control centre**: Wi-Fi, Bluetooth, volume, brightness, dark mode, do not disturb
- **Mission Control**: top-left hot corner, or Ctrl+Up
- **Mac keyboard shortcuts**: Cmd+C/V/Q/W/Tab/Space, Cmd+arrows, Option+arrows, Cmd+Shift+3/4/5. In terminals, Cmd+C copies and Ctrl+C still interrupts
- **Trackpad gestures**: three or four fingers to switch spaces, open Mission Control, Launchpad or the desktop (needs touchegg, included with Mint)
- **Full-size apps get their own space**, next to the desktop they came from
- Light and dark themes, window buttons on the left
- **One-click undo**: your previous settings are saved and restored exactly

The interface is currently in French.

## En français

MacMint donne à Linux Mint Cinnamon l'apparence et les habitudes d'un Mac : barre des menus, Dock, recherche, Launchpad, raccourcis clavier et gestes. Idéal pour redonner vie à un ancien Mac. Tout est réversible en un clic.

## Install

Requires Linux Mint, Cinnamon edition, on X11. Download the `.deb` from the [latest release](https://github.com/saec-oolivvv/macmint-desktop/releases/latest), then:

```bash
sudo apt install ./macmint-desktop_1.1.0_all.deb
macmint-desktop --apply
```

Log out and back in so every app uses the top bar.

To go back, run `macmint-desktop --revert`, then `sudo apt remove macmint-desktop`.

## Keyboard service

Shortcuts use a small root service, `macmint-keys`. It only takes over the keyboard while a MacMint session is connected, and it records nothing. **Ctrl+Alt+Shift+Esc** gives you the original keyboard back at any time.

## Build

```bash
./build.sh
```

## Made by SAEC

[SAEC](https://saec.me) is a software studio: custom CRM/ERP, security, performance, middleware and websites.

- [MintMail](https://github.com/saec-oolivvv/mintmail): a mail client for Linux, inspired by Spark

Need something built? [saec.me](https://saec.me) · contact@saec.me

## Credits and licence

GPL-3.0. Theme, icons and cursors are based on [WhiteSur](https://github.com/vinceliuice/WhiteSur-gtk-theme) by Vince Liuice (GPL-3.0). The Dock is [Plank](https://launchpad.net/plank).

This project is not affiliated with or endorsed by Apple Inc. or Linux Mint. macOS, Spotlight, Launchpad and Mission Control are trademarks of Apple Inc.
