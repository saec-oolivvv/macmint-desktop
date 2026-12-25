"""MacMint: applies the settings and undoes them, per user.

Every key it changes is stored with its original value in state.json, so the
previous configuration can be restored exactly.
"""
import glob
import json
import os
import shutil
import subprocess
import time

from gi.repository import Gio, GLib

from i18n import _

VERSION = 3      # increase when apply() changes: the upgrade happens at login
HOME = os.path.expanduser("~")
DATA = os.path.join(GLib.get_user_data_dir(), "macmint")
STATE = os.path.join(DATA, "state.json")
WINDOWS = os.path.join(DATA, "windows.json")
CONFIG = GLib.get_user_config_dir()
PLANK_DIR = os.path.join(CONFIG, "plank/dock1/launchers")
AUTOSTART = os.path.join(CONFIG, "autostart/macmint-dock.desktop")
WALLPAPERS = "/usr/share/backgrounds/macmint/"
PLANK = ("net.launchpad.plank.dock.settings", "/net/launchpad/plank/docks/dock1/")
KEYS = "org.cinnamon.desktop.keybindings"
KEY_PATH = "/org/cinnamon/desktop/keybindings/custom-keybindings/%s/"
SHORTCUTS = [
    ("Spotlight", "macmint-spotlight", "<Super>space"),
    ("Launchpad", "macmint-launchpad", "<Super><Shift>space"),
]
# Replaced by the menu bar and the Dock
DROPPED = {"menu@cinnamon.org", "separator@cinnamon.org", "grouped-window-list@cinnamon.org",
           "window-list@cinnamon.org", "panel-launchers@cinnamon.org", "show-desktop@cinnamon.org",
           "cornerbar@cinnamon.org", "Cinnamenu@json", "CinnVIIStarkMenu@NikoKrause"}
OURS = ["macmint-menu@saec", "macmint-spotlight@saec", "macmint-control@saec"]


class MacMintError(Exception):
    pass


def _settings(schema, path=None):
    found = Gio.SettingsSchemaSource.get_default().lookup(schema, True)
    if not found:
        return None, None
    return Gio.Settings.new_full(found, None, path), found


def load_state():
    try:
        with open(STATE) as f:
            return json.load(f)
    except FileNotFoundError:
        return None


def save_state(state):
    os.makedirs(DATA, exist_ok=True)
    tmp = STATE + ".tmp"
    with open(tmp, "w") as f:
        json.dump(state, f, indent=1)
    os.replace(tmp, STATE)


def is_active():
    return load_state() is not None


def put(state, schema, key, value, path=None):
    """Writes a key (value as GVariant text) and remembers the old one."""
    settings, found = _settings(schema, path)
    if not settings or not found.has_key(key):
        return False
    ident = "|".join((schema, path or "", key))
    if ident not in state["keys"]:
        old = settings.get_user_value(key)
        state["keys"][ident] = old.print_(True) if old is not None else None
        save_state(state)
    kind = found.get_key(key).get_value_type()
    settings.set_value(key, GLib.Variant.parse(kind, value, None, None))
    return True


def text(value):
    return GLib.Variant("s", value).print_(False)


def strings(values):
    return GLib.Variant("as", values).print_(True)


# --------------------------------------------------------------- appearance
def is_dark():
    settings = _settings("org.cinnamon.desktop.interface")[0]
    return bool(settings) and "dark" in settings.get_string("gtk-theme").lower()


def set_mode(dark, state=None, wallpaper=False):
    state = state or load_state()
    if state is None:
        raise MacMintError(_("Turn MacMint on first."))
    theme = "WhiteSur-Dark" if dark else "WhiteSur-Light"
    icons = "WhiteSur-dark" if dark else "WhiteSur"
    scheme = "prefer-dark" if dark else "prefer-light"
    for schema in ("org.cinnamon.desktop.interface", "org.gnome.desktop.interface"):
        put(state, schema, "gtk-theme", text(theme))
        put(state, schema, "icon-theme", text(icons))
        put(state, schema, "cursor-theme", text("WhiteSur-cursors"))
    put(state, "org.gnome.desktop.interface", "color-scheme", text(scheme))
    put(state, "org.x.apps.portal", "color-scheme", text(scheme))
    put(state, "org.cinnamon.theme", "name", text(theme))
    put(state, "org.cinnamon.desktop.wm.preferences", "theme", text(theme))
    put(state, PLANK[0], "theme", text("MacMint-Dark" if dark else "MacMint-Light"), PLANK[1])
    background = _settings("org.cinnamon.desktop.background")[0]
    if background and (wallpaper or WALLPAPERS in background.get_string("picture-uri")):
        put(state, "org.cinnamon.desktop.background", "picture-uri",
            text("file://" + WALLPAPERS + ("dark.jpg" if dark else "light.jpg")))
        put(state, "org.cinnamon.desktop.background", "picture-options", text("zoom"))


# ------------------------------------------------------------------ panel
def build_applets(current, next_id):
    """Keeps the user's own applets on the right (network, sound…) and adds ours."""
    entries = []
    for entry in current:
        parts = entry.split(":")
        if len(parts) >= 4:
            entries.append((parts[0], parts[1], int(parts[2]) if parts[2].isdigit() else 0,
                            parts[3], parts[4] if len(parts) > 4 else None))
    if not entries:
        entries = [("panel1", "right", 0, "systray@cinnamon.org", None)]
    main = entries[0][0]
    right = [e for e in sorted(entries, key=lambda e: e[2])
             if e[0] == main and e[1] == "right" and e[3] not in DROPPED and e[3] not in OURS]
    calendar = [e for e in entries if e[3] == "calendar@cinnamon.org"][:1]
    right = [(e[3], e[4]) for e in right if e[3] != "calendar@cinnamon.org"]
    right += [("macmint-spotlight@saec", None), ("macmint-control@saec", None),
              ("calendar@cinnamon.org", calendar[0][4] if calendar else None)]
    result = []
    for zone, items in (("left", [("macmint-menu@saec", None)]), ("right", right)):
        for order, (uuid, ident) in enumerate(items):
            if ident is None:
                ident, next_id = str(next_id), next_id + 1
            result.append("panel1:%s:%d:%s:%s" % (zone, order, uuid, ident))
    return result, next_id


def setup_panel(state):
    cinnamon, _ = _settings("org.cinnamon")
    current = cinnamon.get_strv("enabled-applets")
    if any(OURS[0] in entry for entry in current):
        return
    applets, next_id = build_applets(current, cinnamon.get_int("next-applet-id"))
    put(state, "org.cinnamon", "next-applet-id", str(next_id))
    put(state, "org.cinnamon", "enabled-applets", strings(applets))
    put(state, "org.cinnamon", "panels-enabled", "['1:0:top']")
    put(state, "org.cinnamon", "panels-height", "['1:28']")
    put(state, "org.cinnamon", "panels-autohide", "['1:false']")
    put(state, "org.cinnamon", "panel-zone-symbolic-icon-sizes",
        text('[{"panelId": 1, "left": 16, "center": 16, "right": 16}]'))
    put(state, "org.cinnamon", "panel-zone-icon-sizes",
        text('[{"panelId": 1, "left": 16, "center": 16, "right": 16}]'))
    calendar_format(state, applets)


def calendar_format(state, applets):
    ident = next(e.split(":")[4] for e in applets if "calendar@cinnamon.org" in e)
    folder = os.path.join(CONFIG, "cinnamon/spices/calendar@cinnamon.org")
    path = os.path.join(folder, ident + ".json")
    old = None
    try:
        with open(path) as f:
            old = f.read()
        config = json.loads(old)
    except (FileNotFoundError, ValueError):
        try:
            with open("/usr/share/cinnamon/applets/calendar@cinnamon.org/settings-schema.json") as f:
                config = json.load(f)
        except FileNotFoundError:
            return
        for item in config.values():
            if isinstance(item, dict) and "default" in item:
                item.setdefault("value", item["default"])
    if "use-custom-format" not in config or config["use-custom-format"].get("value"):
        return
    config["use-custom-format"]["value"] = True
    config["custom-format"]["value"] = "%a %-d %b  %H:%M"
    state["files"].setdefault(path, old)
    save_state(state)
    os.makedirs(folder, exist_ok=True)
    with open(path, "w") as f:
        json.dump(config, f, indent=4, ensure_ascii=False)


# --------------------------------------------------------------------- Dock
def _desktop_file(*names):
    for name in names:
        if not name:
            continue
        for base in [GLib.get_user_data_dir(), *GLib.get_system_data_dirs(),
                     "/var/lib/flatpak/exports/share"]:
            path = os.path.join(base, "applications", name)
            if os.path.exists(path):
                return path
    return None


def _default_app(mime):
    app = Gio.AppInfo.get_default_for_type(mime, False)
    return app.get_id() if app else None


def dock_launchers():
    mintmail = sorted(glob.glob("/usr/share/applications/*mintmail*.desktop"))
    shellmint = sorted(glob.glob("/usr/share/applications/*shellmint*.desktop"))
    wanted = [
        ("nemo.desktop",), ("macmint-launchpad.desktop",),
        (_default_app("x-scheme-handler/http"), "firefox.desktop", "google-chrome.desktop"),
        (os.path.basename(mintmail[0]) if mintmail else None, _default_app("x-scheme-handler/mailto"),
         "thunderbird.desktop"),
        ("org.gnome.Calendar.desktop",), ("pix.desktop", "org.x.pix.desktop"),
        ("org.gnome.Rhythmbox3.desktop", "rhythmbox.desktop"),
        ("sticky.desktop",), ("org.gnome.Terminal.desktop",),
        (os.path.basename(shellmint[0]) if shellmint else None,),
        ("mintinstall.desktop",), ("cinnamon-settings.desktop",),
    ]
    paths = []
    for names in wanted:
        path = _desktop_file(*names)
        if path and path not in paths:
            paths.append(path)
    return ["file://" + p for p in paths] + ["docklet://trash"]


def setup_dock(state):
    if not state.get("dock"):
        backup = os.path.join(DATA, "plank-launchers")
        if os.path.isdir(PLANK_DIR):
            shutil.rmtree(backup, ignore_errors=True)
            os.makedirs(DATA, exist_ok=True)
            shutil.move(PLANK_DIR, backup)
        state["dock"] = {"backup": os.path.isdir(backup),
                         "was_running": subprocess.run(["pgrep", "-u", str(os.getuid()), "-x", "plank"],
                                                       capture_output=True).returncode == 0}
        save_state(state)
        stop_dock()
        os.makedirs(PLANK_DIR, exist_ok=True)
        names = []
        for uri in dock_launchers():
            stem = os.path.basename(uri).replace(".desktop", "")
            names.append(stem + ".dockitem")
            with open(os.path.join(PLANK_DIR, names[-1]), "w") as f:
                f.write("[PlankDockItemPreferences]\nLauncher=%s\n" % uri)
        put(state, PLANK[0], "dock-items", strings(names), PLANK[1])
    for key, value in (("position", "'bottom'"), ("alignment", "'center'"), ("icon-size", "52"),
                       ("zoom-enabled", "true"), ("zoom-percent", "150"), ("hide-mode", "'window-dodge'"),
                       ("show-dock-item", "false")):
        put(state, PLANK[0], key, value, PLANK[1])
    os.makedirs(os.path.dirname(AUTOSTART), exist_ok=True)
    with open(AUTOSTART, "w") as f:
        f.write("[Desktop Entry]\nType=Application\nName=MacMint Dock\nExec=plank\n"
                "OnlyShowIn=X-Cinnamon;\nX-GNOME-Autostart-Delay=2\nNoDisplay=true\n")


def stop_dock():
    subprocess.run(["pkill", "-u", str(os.getuid()), "-x", "plank"], check=False)
    time.sleep(0.5)


def start_dock():
    if subprocess.run(["pgrep", "-u", str(os.getuid()), "-x", "plank"], capture_output=True).returncode:
        subprocess.Popen(["plank"], start_new_session=True, stdin=subprocess.DEVNULL,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


# --------------------------------------------------------------- shortcuts
def _used_accels():
    """Every Cinnamon shortcut already in use, including by another package."""
    used = set()
    source = Gio.SettingsSchemaSource.get_default()
    for schema in source.list_schemas(True)[0]:
        if not schema.startswith(("org.cinnamon.desktop.keybindings", "org.cinnamon.muffin.keybindings")):
            continue
        settings = Gio.Settings.new(schema)
        for key in settings.list_keys():
            value = settings.get_value(key)
            if value.get_type_string() == "as":
                used.update(value.unpack())
    keys, _ = _settings(KEYS)
    for name in keys.get_strv("custom-list"):
        item, _ = _settings(KEYS + ".custom-keybinding", KEY_PATH % name)
        used.update(item.get_strv("binding"))
    return {_normal(a) for a in used if a}


def _normal(accel):
    accel = accel.lower().replace("<primary>", "<control>").replace("<ctrl>", "<control>")
    mods, _, key = accel.rpartition(">")
    return (frozenset(m.strip("<") for m in mods.split(">") if m), key)


def setup_shortcuts(state):
    keys, _ = _settings(KEYS)
    used, names, skipped = _used_accels(), keys.get_strv("custom-list"), []
    commands = {_settings(KEYS + ".custom-keybinding", KEY_PATH % n)[0].get_string("command") for n in names}
    for label, command, accel in SHORTCUTS:
        if command in commands:
            continue
        if _normal(accel) in used:
            skipped.append(label)
            continue
        number = 0
        while "custom%d" % number in names:
            number += 1
        name = "custom%d" % number
        item, _ = _settings(KEYS + ".custom-keybinding", KEY_PATH % name)
        item.set_string("name", "MacMint – " + label)
        item.set_string("command", command)
        item.set_strv("binding", [accel])
        names.append(name)
        Gio.Settings.sync()
        keys.set_strv("custom-list", names)
    for key, accel in (("switch-to-workspace-up", "<Control>Up"), ("switch-to-workspace-down", "<Control>Down")):
        wm, _ = _settings(KEYS + ".wm")
        if _normal(accel) not in used:
            put(state, KEYS + ".wm", key, strings(wm.get_strv(key) + [accel]))
    return skipped


def remove_shortcuts():
    keys, _ = _settings(KEYS)
    names, ours = keys.get_strv("custom-list"), {s[1] for s in SHORTCUTS}
    for name in list(names):
        item, _ = _settings(KEYS + ".custom-keybinding", KEY_PATH % name)
        if item.get_string("command") in ours:
            names.remove(name)
            for key in ("name", "command", "binding"):
                item.reset(key)
    keys.set_strv("custom-list", names)


# -------------------------------------------------------------- global menu
def set_global_menu(on, state=None):
    state = state or load_state()
    schema = "org.cinnamon.settings-daemon.plugins.xsettings"
    settings = _settings(schema)[0]
    modules = [m for m in settings.get_strv("enabled-gtk-modules") if m != "appmenu-gtk-module"]
    overrides = settings.get_value("overrides").unpack()
    overrides.pop("Gtk/ShellShowsMenubar", None)
    pack = {k: GLib.Variant("i", v) if isinstance(v, int) else GLib.Variant("s", v)
            for k, v in overrides.items() if isinstance(v, (int, str))}
    if on:
        modules.append("appmenu-gtk-module")
        pack["Gtk/ShellShowsMenubar"] = GLib.Variant("i", 1)
    put(state, schema, "enabled-gtk-modules", strings(modules))
    put(state, schema, "overrides", GLib.Variant("a{sv}", pack).print_(True))
    state["global_menu"] = on
    save_state(state)


# ------------------------------------------------------- gestures and keyboard
GESTURES = {
    "swipe-left-3": "WORKSPACE_NEXT::end", "swipe-right-3": "WORKSPACE_PREVIOUS::end",
    "swipe-up-3": "TOGGLE_EXPO::end", "swipe-down-3": "TOGGLE_OVERVIEW::end",
    "swipe-left-4": "WORKSPACE_NEXT::end", "swipe-right-4": "WORKSPACE_PREVIOUS::end",
    "swipe-up-4": "TOGGLE_EXPO::end", "swipe-down-4": "TOGGLE_OVERVIEW::end",
    "pinch-in-3": "EXEC::macmint-launchpad::end", "pinch-out-3": "TOGGLE_DESKTOP::end",
    "pinch-in-4": "EXEC::macmint-launchpad::end", "pinch-out-4": "TOGGLE_DESKTOP::end",
    "tap-3": "",
}


def setup_gestures(state):
    for key, value in GESTURES.items():
        put(state, "org.cinnamon.gestures", key, text(value))
    put(state, "org.cinnamon.gestures", "swipe-percent-threshold", "uint32 20")
    put(state, "org.cinnamon.gestures", "pinch-percent-threshold", "uint32 20")
    put(state, "org.cinnamon.gestures", "enabled", "true")
    touchpad = "org.cinnamon.desktop.peripherals.touchpad"
    for key, value in (("natural-scroll", "true"), ("two-finger-scrolling-enabled", "true"),
                       ("edge-scrolling-enabled", "false"), ("tap-to-click", "true"),
                       ("tap-and-drag", "true"), ("click-method", "'fingers'")):
        put(state, touchpad, key, value)
    put(state, "org.cinnamon.desktop.peripherals.mouse", "natural-scroll", "true")


def other_remapper():
    """Name of another tool that already remaps the keyboard, or None."""
    for name in ("keyd", "xremap", "kinto", "toshy", "xkeysnail", "input-remapper-service", "kmonad", "kanata"):
        found = subprocess.run(["pgrep", "-af", r"(^|[ /])%s( |$|\.py|-)" % name], capture_output=True, text=True).stdout
        # our own service is called keyd.py too
        if any("/usr/lib/macmint-desktop/" not in line for line in found.splitlines()):
            return name
    options = []
    for schema, key in (("org.cinnamon.desktop.input-sources", "xkb-options"),
                        ("org.gnome.desktop.input-sources", "xkb-options"),
                        ("org.gnome.libgnomekbd.keyboard", "options")):
        settings, found = _settings(schema)
        if settings and found.has_key(key):
            options += settings.get_strv(key)
    try:
        query = subprocess.run(["setxkbmap", "-query"], capture_output=True, text=True, check=False).stdout
        options += [part for line in query.splitlines() if line.startswith("options:")
                    for part in line.split(":", 1)[1].strip().split(",")]
    except FileNotFoundError:
        pass
    for option in options:
        if option.startswith(("altwin:", "ctrl:")) and any(w in option for w in ("ctrl", "swap", "win")):
            return _("keyboard option") + " " + option
    return None


def setup_keyboard(state):
    """Turns Mac shortcuts on, unless another tool already does it."""
    other = other_remapper()
    if state.get("version", VERSION) <= 2 and state.get("keyboard_done") is True:
        state["keyboard_done"] = False      # up to 1.1, our own service was taken for another tool
    if not state.get("keyboard_done"):
        put(state, "me.saec.macmint", "keyboard", "false" if other else "true")
        state["keyboard_done"] = True
    return other


# ------------------------------------------------------------------ actions
def restart_cinnamon():
    Gio.Settings.sync()
    try:
        bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
        bus.call_sync("org.Cinnamon", "/org/Cinnamon", "org.Cinnamon", "RestartCinnamon",
                      GLib.Variant("(b)", (True,)), None, Gio.DBusCallFlags.NO_AUTO_START, 5000, None)
    except GLib.Error:
        pass    # Cinnamon drops the connection while restarting


def check():
    if os.getuid() == 0:
        raise MacMintError(_("Run this as your own user, without sudo."))
    if "cinnamon" not in os.environ.get("XDG_CURRENT_DESKTOP", "").lower():
        raise MacMintError(_("MacMint only works with the Cinnamon edition of Linux Mint."))


def apply():
    """Turns MacMint on, or upgrades it. Returns the notes to show."""
    check()
    state = load_state()
    first = state is None
    state = state or {"keys": {}, "files": {}}
    save_state(state)
    set_mode(False if first else is_dark(), state, wallpaper=first)
    for schema in ("org.cinnamon.desktop.interface", "org.gnome.desktop.interface"):
        put(state, schema, "font-name", "'Inter 10'")
    put(state, "org.nemo.desktop", "font", "'Inter 10'")
    for schema in ("org.cinnamon.desktop.wm.preferences", "org.gnome.desktop.wm.preferences"):
        put(state, schema, "button-layout", "'close,minimize,maximize:'")
        put(state, schema, "titlebar-font", "'Inter Semi-Bold 10'")
    put(state, "org.cinnamon.desktop.interface", "gtk-overlay-scrollbars", "true")
    # Like Cmd+Tab: every app, whatever its space
    put(state, "org.cinnamon", "alttab-switcher-show-all-workspaces", "true")
    # Hot corners: top left = Mission Control, bottom right = desktop
    put(state, "org.cinnamon", "hotcorner-layout",
        "['scale:true:150', 'scale:false:0', 'scale:false:0', 'desktop:true:150']")
    set_global_menu(state.get("global_menu", True), state)
    notes = []
    skipped = setup_shortcuts(state)
    other = setup_keyboard(state)
    if other:
        notes.append(_("Your keyboard is already changed by %s: MacMint left its Mac shortcuts off.") % other)
    elif skipped:
        notes.append(_("Shortcut already in use, left as it is: %s.") % ", ".join(skipped))
    setup_gestures(state)
    put(state, "org.cinnamon.desktop.wm.preferences", "num-workspaces",
        str(_settings("org.cinnamon.desktop.wm.preferences")[0].get_int("num-workspaces")))
    setup_dock(state)
    setup_panel(state)
    state["version"] = VERSION
    save_state(state)
    restart_cinnamon()
    start_dock()
    return notes


def revert():
    check()
    state = load_state()
    if state is None:
        raise MacMintError(_("MacMint is not on."))
    stop_dock()
    remove_shortcuts()
    for ident, old in state["keys"].items():
        schema, path, key = ident.split("|")
        settings, found = _settings(schema, path or None)
        if not settings or not found.has_key(key):
            continue
        if old is None:
            settings.reset(key)
        else:
            settings.set_value(key, GLib.Variant.parse(None, old, None, None))
    for path, old in state["files"].items():
        if old is None:
            if os.path.exists(path):
                os.remove(path)
        else:
            with open(path, "w") as f:
                f.write(old)
    if os.path.exists(AUTOSTART):
        os.remove(AUTOSTART)
    dock = state.get("dock") or {}
    shutil.rmtree(PLANK_DIR, ignore_errors=True)
    if dock.get("backup"):
        shutil.move(os.path.join(DATA, "plank-launchers"), PLANK_DIR)
    os.remove(STATE)
    if os.path.exists(WINDOWS):
        os.remove(WINDOWS)
    restart_cinnamon()
    if dock.get("was_running"):
        start_dock()
