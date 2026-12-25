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
- Light and dark themes, window buttons on the left
- **One-click undo**: your previous settings are saved and restored exactly

The interface is currently in French.

## Install

Requires Linux Mint, Cinnamon edition, on X11.

```bash
sudo apt install ./macmint-desktop_1.0.0_all.deb
macmint-desktop --apply
```

To go back, run `macmint-desktop --revert`, then `sudo apt remove macmint-desktop`.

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
