// Reopens the apps of the last session, where they were. Only the app names and
// the window positions are kept, in the user's own folder: no titles, no documents.
const Mainloop = imports.mainloop;
const GLib = imports.gi.GLib;
const Gio = imports.gi.Gio;
const Meta = imports.gi.Meta;
const Cinnamon = imports.gi.Cinnamon;
const ByteArray = imports.byteArray;

const FILE = GLib.build_filenamev([GLib.get_user_data_dir(), 'macmint', 'windows.json']);
const IGNORED = /^(window:|macmint-|cinnamon-|nemo-desktop|plank|org\.gnome\.Screenshot|gnome-screenshot)/;
const SEVERAL = /^(nemo|org\.gnome\.Terminal|gnome-terminal)\.desktop$/;    // started once per window
const QUIET = 8;        // seconds without a closed window before saving: a logout closes them all
const PATIENCE = 60;    // seconds given to slow apps to show up

// Different for each login, the same after a restart of Cinnamon (Alt+F2, r)
function sessionId() {
    return `${GLib.getenv('XDG_SESSION_ID') || ''}|${GLib.getenv('SESSION_MANAGER') || ''}`;
}

var Session = class {
    constructor(settings, spaces) {
        this._settings = settings;
        this._spaces = spaces;
        this._tracker = Cinnamon.WindowTracker.get_default();
        this._timers = new Set();
        this._closed = 0;
        this._waiting = null;       // app -> window places still to give back
        this._signals = [
            [global.display, global.display.connect('window-created', (d, w) => this._created(w))],
            [global.window_manager, global.window_manager.connect('destroy', () => this._destroyed())],
            [settings, settings.connect('changed::restore', () => this._toggled())],
        ];
        this._over = Gio.DBus.session.signal_subscribe('org.gnome.SessionManager', 'org.gnome.SessionManager',
            'SessionOver', '/org/gnome/SessionManager', null, Gio.DBusSignalFlags.NONE, () => { this._ended = true; });
        let last = this._load();
        if (settings.get_boolean('restore') && last && last.session !== sessionId() && last.windows.length && !(last.tries >= 3)) {
            this._waiting = new Map();
            this._later(3000, () => this._restore(last));     // after Spaces has settled
        }
        this._every(10, () => this.save());
    }

    _later(ms, action) {
        let id = Mainloop.timeout_add(ms, () => { this._timers.delete(id); action(); return false; });
        this._timers.add(id);
    }
    _every(seconds, action) {
        this._timers.add(Mainloop.timeout_add_seconds(seconds, () => { action(); return true; }));
    }

    _load() {
        try {
            let data = JSON.parse(ByteArray.toString(GLib.file_get_contents(FILE)[1]));
            return Array.isArray(data.windows) ? data : null;
        } catch (e) { return null; }        // first session
    }
    _write(windows, session = sessionId(), tries = 0) {
        let text = JSON.stringify({ session, tries, windows });
        if (text === this._written) return;         // nothing moved: leave the disk alone
        try {
            GLib.mkdir_with_parents(GLib.path_get_dirname(FILE), 0o700);
            GLib.file_set_contents(FILE, text);
            this._written = text;
        } catch (e) { global.logError(e); }
    }
    _toggled() {
        if (this._settings.get_boolean('restore')) this.save(true);
        else {
            GLib.unlink(FILE);
            this._written = null;
        }
    }

    // ---- saving
    _appId(win) {
        if (win.get_window_type() !== Meta.WindowType.NORMAL || win.get_transient_for() || win.is_skip_taskbar()) return null;
        let app = this._tracker.get_window_app(win);
        let id = app && app.get_id();
        return id && id.endsWith('.desktop') && !IGNORED.test(id) ? id : null;
    }
    // now: just before leaving, from the MacMint menu
    save(now) {
        if (this._ended || this._waiting || !this._settings.get_boolean('restore')) return;
        if (!now && GLib.get_monotonic_time() / 1e6 - this._closed < QUIET) return;
        let focused = global.display.focus_window;
        let windows = [];
        for (let actor of global.get_window_actors()) {
            let win = actor.meta_window;
            let app = this._appId(win);
            if (!app) continue;
            let r = win.get_frame_rect();
            windows.push({ app, x: r.x, y: r.y, w: r.width, h: r.height, desktop: this._spaces.desktopOf(win),
                           max: win.get_maximized() === Meta.MaximizeFlags.BOTH, full: win.is_fullscreen(),
                           min: win.minimized, focus: win === focused });
        }
        this._write(windows);
    }
    _destroyed() { this._closed = GLib.get_monotonic_time() / 1e6; }

    // ---- restoring
    _restore({ windows, session, tries }) {
        // The file only takes this session's name at the end: if Cinnamon restarts in the
        // middle, the rest comes back. Three attempts at most.
        this._write(windows, session, (tries || 0) + 1);
        let system = Cinnamon.AppSystem.get_default();
        this._spaces.quiet = true;
        for (let place of windows) {
            if (!system.lookup_app(place.app)) continue;    // uninstalled since
            if (!this._waiting.has(place.app)) this._waiting.set(place.app, []);
            this._waiting.get(place.app).push(place);
        }
        let delay = 0;
        for (let [id, places] of this._waiting) {
            let app = system.lookup_app(id);
            let open = app.get_windows().filter(w => this._appId(w) === id);
            let missing = (SEVERAL.test(id) ? places.length : 1) - open.length;
            open.forEach(w => this._created(w));            // already there: autostart
            for (let i = 0; i < missing; i++, delay += 500) {
                this._later(delay, () => {
                    try {
                        if (app.get_windows().length) app.open_new_window(-1);
                        else app.activate();
                    } catch (e) { global.logError(e); }
                });
            }
        }
        this._later(PATIENCE * 1000, () => this._finish());
        this._check();
    }
    _created(win, tries = 0) {
        if (!this._waiting) return;
        this._later(tries ? 500 : 250, () => {
            if (!this._waiting || !win.get_compositor_private()) return;       // closed meanwhile: a splash screen
            let id = this._appId(win);
            if (!id && tries < 4) { this._created(win, tries + 1); return; }   // the app is not known yet
            let places = id && this._waiting.get(id);
            if (!places || !places.length) return;
            this._place(win, places.shift());
            this._check();
        });
    }
    _visible(p) {
        for (let i = 0; i < global.display.get_n_monitors(); i++) {
            let m = global.display.get_monitor_geometry(i);
            if (p.x + p.w > m.x + 80 && p.x < m.x + m.width - 80 && p.y >= m.y - 5 && p.y < m.y + m.height - 80) return true;
        }
        return false;       // on a screen that is no longer connected
    }
    _place(win, p) {
        let desktop = this._spaces.desktop(p.desktop);
        if (desktop && desktop !== win.get_workspace()) win.change_workspace(desktop);
        if (!p.max && !p.full && p.w > 50 && p.h > 50 && this._visible(p)) {
            if (win.get_maximized()) win.unmaximize(Meta.MaximizeFlags.BOTH);
            win.move_resize_frame(false, p.x, p.y, p.w, p.h);
        }
        if (p.max || p.full) win.maximize(Meta.MaximizeFlags.BOTH);     // full screen comes back as a large window
        if (p.min) win.minimize();
        if (p.focus) this._focus = win;
    }
    _check() {
        if ([...this._waiting.values()].every(places => !places.length)) this._later(1200, () => this._finish());
    }
    _finish() {
        if (!this._waiting) return;
        this._waiting = null;
        this._spaces.quiet = false;
        let win = this._focus;
        this._focus = null;
        if (win && win.get_compositor_private() && !win.minimized) {
            let now = global.get_current_time();
            win.get_workspace().activate_with_focus(win, now);
        }
        this.save(true);
    }

    destroy() {
        this._timers.forEach(id => Mainloop.source_remove(id));
        this._signals.forEach(([o, id]) => o.disconnect(id));
        Gio.DBus.session.signal_unsubscribe(this._over);
        this._spaces.quiet = false;
    }
};
