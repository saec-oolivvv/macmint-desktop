// A maximised (or full-screen) window moves to its own space, to the right of the
// desktop it came from; it goes back there when restored or closed.
const Main = imports.ui.main;
const Mainloop = imports.mainloop;
const Meta = imports.gi.Meta;

var Spaces = class {
    constructor(settings) {
        this._settings = settings;
        this._wm = global.workspace_manager;
        this._windows = new Map();      // window -> { signals, timer, space, home }
        this._created = global.display.connect('window-created', (d, w) => this._track(w));
        this._changed = this._wm.connect('notify::n-workspaces', () => this._remember());
        for (let actor of global.get_window_actors()) this._track(actor.meta_window);
        // Let Cinnamon recreate its desktops before counting them
        this._start = Mainloop.timeout_add(1500, () => { this._start = 0; this._settle(); return false; });
    }
    _all() { return [...this._windows.values()]; }
    _remember() {
        let count = this._wm.n_workspaces - this._all().filter(s => s.space).length;
        if (count > 0 && !this._busy && !this._start) this._settings.set_int('desktops', count);
    }
    // Back to the user's own number of desktops, without the spaces of an earlier session
    _settle() {
        // After Cinnamon restarts, recognise the spaces already in place
        for (let [win, state] of this._windows) {
            let ws = win.get_workspace();
            if (!ws || ws.index() === 0 || !this._big(win) || this._normal(ws).length !== 1) continue;
            state.space = ws;
            for (let i = ws.index() - 1; i >= 0 && !state.home; i--) {
                let left = this._wm.get_workspace_by_index(i);
                let taken = [...this._windows].some(([w]) => w !== win && this._big(w) && w.get_workspace() === left);
                if (!taken || i === 0) state.home = left;
            }
        }
        for (let win of this._windows.keys()) this._queue(win);
        let wanted = this._settings.get_int('desktops');
        if (!wanted) { this._remember(); return; }
        let extra = this._wm.n_workspaces - wanted - this._all().filter(s => s.space).length;
        this._busy = true;
        for (let i = this._wm.n_workspaces - 1; i > 0 && extra > 0; i--) {
            let ws = this._wm.get_workspace_by_index(i);
            if (ws !== this._wm.get_active_workspace() && this._normal(ws).length === 0) {
                Main._removeWorkspace(ws);
                extra--;
            }
        }
        for (; extra < 0 && this._wm.n_workspaces < 30; extra++)
            this._wm.append_new_workspace(false, global.get_current_time());
        this._busy = false;
    }
    _normal(ws) {
        return ws.list_windows().filter(w => w.get_window_type() === Meta.WindowType.NORMAL && !w.is_on_all_workspaces());
    }
    _big(w) { return w.is_fullscreen() || w.get_maximized() === Meta.MaximizeFlags.BOTH; }
    _alive(ws) {
        for (let i = 0; i < this._wm.n_workspaces; i++) if (this._wm.get_workspace_by_index(i) === ws) return true;
        return false;
    }
    _track(win) {
        if (this._windows.has(win) || win.get_window_type() !== Meta.WindowType.NORMAL) return;
        let state = { timer: 0, space: null, home: null, signals: [] };
        this._windows.set(win, state);
        for (let p of ['maximized-horizontally', 'maximized-vertically', 'fullscreen', 'minimized'])
            state.signals.push(win.connect('notify::' + p, () => this._queue(win)));
        state.signals.push(win.connect('unmanaged', () => this._gone(win)));
        this._queue(win);
    }
    _queue(win) {
        let state = this._windows.get(win);
        if (!state) return;
        if (state.timer) Mainloop.source_remove(state.timer);
        state.timer = Mainloop.timeout_add(220, () => { state.timer = 0; this._evaluate(win, state); return false; });
    }
    _evaluate(win, state) {
        if (this._start) return;        // handled later by _settle()
        if (state.space && win.minimized) {
            if (state.space === this._wm.get_active_workspace()) this._home(state).activate(global.get_current_time());
            return;
        }
        let big = this._big(win) && !win.minimized;
        if (big && !state.space) this._enter(win, state);
        else if (!big && state.space) this._leave(win, state);
    }
    _enter(win, state) {
        if (!this._settings.get_boolean('spaces') || win.is_on_all_workspaces() || win.get_transient_for()) return;
        if (win.get_monitor() !== global.display.get_primary_monitor()) return;
        let home = win.get_workspace();
        if (!home || this._wm.n_workspaces >= 30) return;
        let visible = home === this._wm.get_active_workspace();
        this._busy = true;
        // An app space belongs to a desktop, never to another space
        let owner = this._all().find(s => s.space === home);
        let ws = this._wm.append_new_workspace(false, global.get_current_time());
        this._wm.reorder_workspace(ws, home.index() + 1);
        state.space = ws;
        state.home = owner && owner.home ? owner.home : home;
        win.change_workspace(ws);
        this._busy = false;
        if (visible && !this.quiet) ws.activate_with_focus(win, global.get_current_time());
    }
    // Number of a window's desktop, app spaces not counted, and the way back
    desktopOf(win) {
        let state = this._windows.get(win);
        let own = state && state.space && state.home && this._alive(state.home) ? state.home : win.get_workspace();
        return Math.max(0, this._desktops().indexOf(own));
    }
    desktop(number) { return this._desktops()[number] || null; }
    _desktops() {
        let spaces = this._all().map(s => s.space).filter(Boolean);
        let all = [];
        for (let i = 0; i < this._wm.n_workspaces; i++) all.push(this._wm.get_workspace_by_index(i));
        return all.filter(ws => !spaces.includes(ws));
    }
    _home(state) { return state.home && this._alive(state.home) ? state.home : this._wm.get_workspace_by_index(0); }
    _leave(win, state) {
        let home = this._home(state);
        let shown = state.space === this._wm.get_active_workspace();
        if (win.get_workspace() === state.space) win.change_workspace(home);
        if (shown) home.activate_with_focus(win, global.get_current_time());
        this._close(state, home);
    }
    _close(state, home) {
        let ws = state.space;
        state.space = state.home = null;
        if (!this._alive(ws) || ws === home) return;
        this._busy = true;
        this._normal(ws).forEach(w => w.change_workspace(home));
        Main._removeWorkspace(ws);
        this._busy = false;
    }
    _gone(win) {
        let state = this._windows.get(win);
        if (!state) return;
        this._windows.delete(win);
        if (state.timer) Mainloop.source_remove(state.timer);
        if (!state.space) return;
        let home = this._home(state);
        let others = this._alive(state.space) ? this._normal(state.space).filter(w => w !== win) : [];
        if (state.space === this._wm.get_active_workspace()) {
            if (others.length) home.activate_with_focus(others[0], global.get_current_time());
            else home.activate(global.get_current_time());
        }
        this._close(state, home);
    }
    toggle(win) {
        if (win.is_fullscreen()) win.unmake_fullscreen();
        else if (win.get_maximized() === Meta.MaximizeFlags.BOTH) win.unmaximize(Meta.MaximizeFlags.BOTH);
        else win.maximize(Meta.MaximizeFlags.BOTH);
    }
    destroy() {
        if (this._start) Mainloop.source_remove(this._start);
        global.display.disconnect(this._created);
        this._wm.disconnect(this._changed);
        for (let [win, state] of this._windows) {
            state.signals.forEach(id => win.disconnect(id));
            if (state.timer) Mainloop.source_remove(state.timer);
        }
        this._windows.clear();
    }
};
