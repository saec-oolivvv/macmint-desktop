#!/bin/bash
# Construit macmint-desktop_<version>_all.deb (nécessite git, dpkg-dev, xz-utils et un accès à GitHub).
set -euo pipefail
cd "$(dirname "$0")"
VERSION=$(cat VERSION)
GTK_COMMIT=d5782652d412137e26fb8ff55b55a5572e4c6995
ICON_COMMIT=73d8040da51a9ed74e47c7366e7e9ff437601a5c
CURSOR_COMMIT=e190baf618ed95ee217d2fd45589bd309b37672b
SRC=$PWD/build/src
PKG=$PWD/build/pkg

fetch() {   # nom commit
    if [ ! -d "$SRC/$1" ]; then
        git init -q "$SRC/$1"
        git -C "$SRC/$1" remote add origin "https://github.com/vinceliuice/$1"
    fi
    git -C "$SRC/$1" fetch -q --depth 1 origin "$2"
    git -C "$SRC/$1" checkout -qf "$2"
}
mkdir -p "$SRC"
fetch WhiteSur-gtk-theme "$GTK_COMMIT"
fetch WhiteSur-icon-theme "$ICON_COMMIT"
fetch WhiteSur-cursors "$CURSOR_COMMIT"

rm -rf "$PKG"
cp -a package "$PKG"
cd "$PKG"
ICONS=usr/share/icons
mkdir -p usr/share/themes
for mode in Light Dark; do
    tar xf "$SRC/WhiteSur-gtk-theme/release/WhiteSur-$mode.tar.xz" -C usr/share/themes
    theme=usr/share/themes/WhiteSur-$mode
    mkdir -p "usr/share/plank/themes/MacMint-$mode"
    cp "$theme/plank/dock.theme" "usr/share/plank/themes/MacMint-$mode/"
    rm -rf "$theme"/{gnome-shell,unity,xfwm4,plank}
done
bash "$SRC/WhiteSur-icon-theme/install.sh" -d "$PKG/$ICONS" >/dev/null 2>&1
rm -f $ICONS/WhiteSur*/icon-theme.cache

# Logos de marque remplacés par celui de MacMint
LOGO=$ICONS/hicolor/scalable/apps/macmint-logo
find $ICONS/WhiteSur* -name 'folder-apple*' -delete
find $ICONS/WhiteSur* \( -name 'start-here*' -o -name 'distributor-logo*' \) -not -type d | while read -r file; do
    rm "$file"
    case $file in
        *symbolic*) cp "$LOGO-symbolic.svg" "$file" ;;
        *) cp "$LOGO.svg" "$file" ;;
    esac
done
sed -i 's/^Inherits=.*/Inherits=Mint-Y,Adwaita,hicolor/' $ICONS/WhiteSur*/index.theme
cp -r "$SRC/WhiteSur-cursors/dist" $ICONS/WhiteSur-cursors
rm -rf $ICONS/WhiteSur-cursors/cursors_scalable

printf 'macmint-desktop (%s) stable; urgency=medium\n\n  * Raccourcis clavier Mac, gestes, applis agrandies dans leur espace, icônes\n\n -- SAEC HOLDING LTD <contact@saec.me>  Fri, 25 Dec 2026 18:00:00 +0100\n' "$VERSION" \
    | gzip -9n > usr/share/doc/macmint-desktop/changelog.gz
find . -name __pycache__ -prune -exec rm -rf {} +
chmod -R u+rwX,go+rX,go-w .
chmod 755 DEBIAN/p* usr/bin/* usr/lib/macmint-desktop/keyd.py
cat > DEBIAN/control <<E
Package: macmint-desktop
Version: $VERSION
Section: x11
Priority: optional
Architecture: all
Installed-Size: $(du -sk --exclude=DEBIAN . | cut -f1)
Maintainer: SAEC HOLDING LTD <contact@saec.me>
Homepage: https://saec.me
Depends: cinnamon (>= 5.4), plank, python3 (>= 3.8), python3-gi, python3-evdev, gir1.2-gtk-3.0, appmenu-gtk3-module, fonts-inter, procps, psmisc, x11-utils, x11-xkb-utils, xdg-utils
Recommends: touchegg, nemo-preview | gnome-sushi, appmenu-gtk2-module, gnome-screenshot, network-manager, rfkill
Description: Bureau façon macOS pour Linux Mint Cinnamon
 Barre des menus globale, Dock, Spotlight, Launchpad, Centre de contrôle,
 thème clair et sombre. Les réglages d'origine sont sauvegardés et peuvent
 être rétablis depuis l'application MacMint.
E
dpkg-deb --root-owner-group -Zxz --build . "../../macmint-desktop_${VERSION}_all.deb"
