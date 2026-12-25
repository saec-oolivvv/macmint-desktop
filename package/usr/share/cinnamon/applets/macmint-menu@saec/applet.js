// MacMint: system menu + global menu of the active app.
// Two protocols: org.gtk.Menus (GTK, LibreOffice) and com.canonical.dbusmenu (Qt, Firefox, Electron).
const Applet = imports.ui.applet;
const PopupMenu = imports.ui.popupMenu;
const Main = imports.ui.main;
const Util = imports.misc.util;
const Mainloop = imports.mainloop;
const Gio = imports.gi.Gio;
const GLib = imports.gi.GLib;
const St = imports.gi.St;
const Meta = imports.gi.Meta;
const Cinnamon = imports.gi.Cinnamon;
imports.searchPath.push('/usr/share/macmint-desktop');
const { tr } = imports.macmintI18n;
const { Spaces } = require('./spaces');
const { Keys } = require('./keys');
const { Session } = require('./session');

const REGISTRAR = 'com.canonical.AppMenu.Registrar';
const REGISTRAR_PATH = '/com/canonical/AppMenu/Registrar';
const REGISTRAR_XML = `<node><interface name="${REGISTRAR}">
  <method name="RegisterWindow"><arg type="u" direction="in"/><arg type="o" direction="in"/></method>
  <method name="UnregisterWindow"><arg type="u" direction="in"/></method>
  <method name="GetMenuForWindow"><arg type="u" direction="in"/><arg type="s" direction="out"/><arg type="o" direction="out"/></method>
  <method name="GetMenus"><arg type="a(uso)" direction="out"/></method>
  <signal name="WindowRegistered"><arg type="u"/><arg type="s"/><arg type="o"/></signal>
  <signal name="WindowUnregistered"><arg type="u"/></signal>
</interface></node>`;
const DBUSMENU = 'com.canonical.dbusmenu';
const MAX_DEPTH = 6;

function clean(label) {
    return (label || '').replace(/_(.)/g, '$1');
}

function call(dest, path, iface, method, params, callback) {
    Gio.DBus.session.call(dest, path, iface, method, params, null, Gio.DBusCallFlags.NONE, 3000, null, (c, r) => {
        let out = null;
        try { out = c.call_finish(r); } catch (e) { /* the app exports nothing */ }
        if (callback) callback(out);
    });
}

// ---- Menu registrar -------------------------------------------------
// Qt, GTK and Firefox only export their menus if this service exists when they
// start. The table is kept in the session to survive a Cinnamon restart
// (Alt+F2, r).
class Registrar {
    constructor(onRegister) {
        this._onRegister = onRegister;
        this._file = GLib.build_filenamev([GLib.get_user_runtime_dir(), 'macmint-menus.json']);
        this._menus = {};
        try { this._menus = JSON.parse(imports.byteArray.toString(GLib.file_get_contents(this._file)[1])); }
        catch (e) { /* first login */ }
        this._object = Gio.DBusExportedObject.wrapJSObject(REGISTRAR_XML, this);
        this._object.export(Gio.DBus.session, REGISTRAR_PATH);
        this._owner = Gio.bus_own_name_on_connection(Gio.DBus.session, REGISTRAR,
            Gio.BusNameOwnerFlags.ALLOW_REPLACEMENT | Gio.BusNameOwnerFlags.REPLACE, null, null);
    }
    _save() {
        try { GLib.file_set_contents(this._file, JSON.stringify(this._menus)); }
        catch (e) { global.logError(e); }
    }
    lookup(xid) { return this._menus[xid] || null; }
    RegisterWindowAsync([xid, path], invocation) {
        let sender = invocation.get_sender();
        this._menus[xid] = [sender, path];
        this._save();
        invocation.return_value(null);
        this._object.emit_signal('WindowRegistered', new GLib.Variant('(uso)', [xid, sender, path]));
        this._onRegister(xid);
    }
    UnregisterWindow(xid) {
        delete this._menus[xid];
        this._save();
        this._object.emit_signal('WindowUnregistered', new GLib.Variant('(u)', [xid]));
    }
    GetMenuForWindow(xid) { return this.lookup(xid) || ['', '/']; }
    GetMenus() { return Object.keys(this._menus).map(x => [Number(x), ...this._menus[x]]); }
    destroy() {
        Gio.bus_unown_name(this._owner);
        this._object.unexport();
    }
}

// ---- GTK menus ---------------------------------------------------------
class GtkBackend {
    constructor(win, onChange) {
        let bus = win.gtk_unique_bus_name;
        this._onChange = onChange;
        this._watched = [];
        this._groups = {};
        let paths = { app: win.gtk_application_object_path, win: win.gtk_window_object_path,
                      unity: win.gtk_menubar_object_path };
        for (let prefix in paths) {
            if (!paths[prefix]) continue;
            let group = Gio.DBusActionGroup.get(Gio.DBus.session, bus, paths[prefix]);
            group.list_actions();       // starts loading
            for (let signal of ['action-added', 'action-removed'])
                this._watched.push([group, group.connect(signal, () => this._onChange())]);
            this._groups[prefix] = group;
        }
        this._model = Gio.DBusMenuModel.get(Gio.DBus.session, bus, win.gtk_menubar_object_path);
        this._seen = new Set();
    }
    _watch(model) {
        if (this._seen.has(model)) return;
        this._seen.add(model);
        this._watched.push([model, model.connect('items-changed', () => this._onChange())]);
    }
    _walk(model, depth) {
        let items = [];
        if (!model || depth > MAX_DEPTH) return items;
        this._watch(model);
        for (let i = 0; i < model.get_n_items(); i++) {
            let section = model.get_item_link(i, 'section');
            if (section) {
                let sub = this._walk(section, depth);
                if (sub.length) {
                    if (items.length) items.push({ sep: true });
                    items.push(...sub);
                }
                continue;
            }
            let str = name => {
                let v = model.get_item_attribute_value(i, name, null);
                return v && v.is_of_type(new GLib.VariantType('s')) ? v.get_string()[0] : null;
            };
            let item = { label: clean(str('label')), enabled: true };
            let submenu = model.get_item_link(i, 'submenu');
            if (submenu) {
                item.children = this._walk(submenu, depth + 1);
                item.enabled = item.children.length > 0;
            } else {
                let action = str('action');
                let target = model.get_item_attribute_value(i, 'target', null);
                let dot = action ? action.indexOf('.') : -1;
                let group = dot > 0 ? this._groups[action.slice(0, dot)] : null;
                let name = action ? action.slice(dot + 1) : null;
                if (group && group.has_action(name)) {
                    item.enabled = group.get_action_enabled(name);
                    let state = group.get_action_state(name);
                    if (state) item.checked = target ? state.equal(target)
                        : state.is_of_type(new GLib.VariantType('b')) && state.get_boolean();
                    item.activate = () => group.activate_action(name, target);
                } else item.enabled = false;
            }
            if (item.label) items.push(item);
        }
        return items;
    }
    tree() { return this._walk(this._model, 0); }
    aboutToShow(item, done) { done(); }
    destroy() {
        for (let [obj, id] of this._watched) obj.disconnect(id);
        this._watched = [];
    }
}

// ---- DBusMenu menus ----------------------------------------------------
class DBusMenuBackend {
    constructor(service, path, onChange) {
        this._service = service;
        this._path = path;
        this._onChange = onChange;
        this._tree = [];
        this._subs = ['LayoutUpdated', 'ItemsPropertiesUpdated'].map(s =>
            Gio.DBus.session.signal_subscribe(service, DBUSMENU, s, path, null, Gio.DBusSignalFlags.NONE,
                () => this._queueFetch()));
        this._fetch();
    }
    _queueFetch() {
        if (this._timer) return;
        this._timer = Mainloop.timeout_add(150, () => { this._timer = 0; this._fetch(); return false; });
    }
    _fetch(done) {
        call(this._service, this._path, DBUSMENU, 'GetLayout', new GLib.Variant('(iias)', [0, -1, []]), out => {
            if (this._dead) return;
            if (out) this._tree = this._parse(out.deep_unpack()[1])[0].children || [];
            this._onChange();
            if (done) done();
        });
    }
    _parse([id, props, children]) {
        let get = (k, d) => {
            let v = props[k];
            return v === undefined ? d : v instanceof GLib.Variant ? v.deep_unpack() : v;
        };
        if (!get('visible', true)) return [];
        if (get('type', '') === 'separator') return [{ sep: true }];
        let item = { id, label: clean(get('label', '')), enabled: get('enabled', true) };
        if (get('toggle-type', '')) item.checked = get('toggle-state', 0) === 1;
        if (get('children-display', '') === 'submenu' || children.length) {
            item.children = [];
            for (let c of children)
                item.children.push(...this._parse(c instanceof GLib.Variant ? c.deep_unpack() : c));
        } else item.activate = () => this._event(id, 'clicked');
        return [item];
    }
    _event(id, name) {
        call(this._service, this._path, DBUSMENU, 'Event',
            new GLib.Variant('(isvu)', [id, name, new GLib.Variant('i', 0), global.get_current_time()]));
    }
    tree() { return this._tree; }
    // Firefox and Electron only fill their menus when they open
    aboutToShow(item, done) {
        this._event(item.id, 'opened');
        call(this._service, this._path, DBUSMENU, 'AboutToShow', new GLib.Variant('(i)', [item.id]),
            () => { if (!this._dead) this._fetch(done); });
    }
    destroy() {
        this._dead = true;
        if (this._timer) Mainloop.source_remove(this._timer);
        this._subs.forEach(s => Gio.DBus.session.signal_unsubscribe(s));
    }
}

// ---- Applet ------------------------------------------------------------
class MenuBarApplet extends Applet.Applet {
    constructor(orientation, panelHeight, instanceId) {
        super(orientation, panelHeight, instanceId);
        this._side = orientation;
        this.actor.set_style('spacing: 0; padding: 0;');
        this.actor.set_track_hover(false);
        this._menus = new PopupMenu.PopupMenuManager(this);
        this._entries = [];
        this._tracker = Cinnamon.WindowTracker.get_default();
        this._backend = null;
        this._win = null;

        this._logo = this._entry(new St.Icon({ icon_name: 'macmint-logo', icon_type: St.IconType.SYMBOLIC, icon_size: 17 }),
            menu => this._fill(menu, this._systemItems()));
        this._app = this._entry(new St.Label({ text: tr('Desktop'), style: 'font-weight: bold;' }),
            menu => this._fill(menu, this._appItems()));
        this._fixed = this._entries.length;

        this._registrar = new Registrar(xid => {
            if (this._win && !this._backend && this._xid(this._win) === xid) this._attach(this._win);
        });
        this._prefs = new Gio.Settings({ schema_id: 'me.saec.macmint' });
        this._spaces = new Spaces(this._prefs);
        this._session = new Session(this._prefs, this._spaces);
        this._keys = new Keys(this._prefs, name => this._action(name));
        this._signals = [
            [global.display, global.display.connect('notify::focus-window', () => this._focusChanged())],
        ];
        this._focusChanged();
    }

    _xid(win) { try { return Number(win.get_xwindow()); } catch (e) { return 0; } }

    _entry(child, fill) {
        let button = new St.Bin({ reactive: true, track_hover: true, style_class: 'applet-box', style: 'padding: 0 9px;', child });
        let menu = new PopupMenu.PopupMenu(button, this._side);
        Main.uiGroup.add_actor(menu.actor);
        menu.actor.hide();
        menu.connect('open-state-changed', (m, open) => {
            if (open) button.add_style_pseudo_class('checked');
            else button.remove_style_pseudo_class('checked');
        });
        let entry = { button, menu, fill, child };
        // Content is built right before opening, on click or hover
        let open = menu.open.bind(menu);
        menu.open = animate => { if (!menu.isOpen) { fill(menu, entry); open(animate); } };
        button.connect('button-press-event', (a, ev) => {
            if (ev.get_button() !== 1) return false;
            if (menu.isOpen) menu.close(false); else menu.open(false);
            return true;
        });
        this._menus.addMenu(menu);
        this.actor.add_actor(button);
        this._entries.push(entry);
        return entry;
    }

    _fill(menu, items) {
        menu.removeAll();
        this._append(menu, items);
    }
    _append(menu, items) {
        for (let it of items) {
            if (it.sep) { menu.addMenuItem(new PopupMenu.PopupSeparatorMenuItem()); continue; }
            if (it.children) {
                let sub = new PopupMenu.PopupSubMenuMenuItem(it.label);
                this._append(sub.menu, it.children);
                menu.addMenuItem(sub);
                continue;
            }
            let item = new PopupMenu.PopupMenuItem(it.label, { reactive: it.enabled !== false });
            if (it.enabled === false) item.setSensitive(false);
            if (it.checked) item.setShowDot(true);
            if (it.activate) item.connect('activate', () => it.activate());
            menu.addMenuItem(item);
        }
    }

    _systemItems() {
        let cmd = (label, line) => ({ label, activate: () => Util.spawnCommandLine(line) });
        let leave = (label, line) => ({ label, activate: () => { this._session.save(true); Util.spawnCommandLine(line); } });
        return [
            cmd(tr('About This PC'), 'cinnamon-settings info'), { sep: true },
            cmd(tr('System Settings…'), 'cinnamon-settings'),
            cmd(tr('MacMint Settings…'), 'macmint-desktop'),
            cmd(tr('About SAEC…'), 'macmint-desktop --about'),
            cmd(tr('Software Manager…'), 'mintinstall'), { sep: true },
            cmd(tr('Force Quit… (click the window)'), 'xkill'), { sep: true },
            cmd(tr('Sleep'), 'systemctl suspend'),
            leave(tr('Restart…'), 'cinnamon-session-quit --reboot'),
            leave(tr('Shut Down…'), 'cinnamon-session-quit --power-off'), { sep: true },
            cmd(tr('Lock Screen'), 'cinnamon-screensaver-command --lock'),
            leave(tr('Log Out…'), 'cinnamon-session-quit --logout'),
        ];
    }

    _windows() {
        let ws = global.workspace_manager.get_active_workspace();
        return ws.list_windows().filter(w => !w.is_skip_taskbar() && w.get_window_type() === Meta.WindowType.NORMAL);
    }
    _appWindows() {
        let app = this._win && this._tracker.get_window_app(this._win);
        return app ? app.get_windows() : this._win ? [this._win] : [];
    }
    _appItems() {
        let win = this._win;
        if (!win) return this._goItems();
        let name = this._app.child.text;
        let mine = this._appWindows();
        return [
            { label: tr('Hide %s', name), activate: () => mine.forEach(w => w.minimize()) },
            { label: tr('Hide Others'), activate: () => this._windows().filter(w => !mine.includes(w)).forEach(w => w.minimize()) },
            { label: tr('Show All'), activate: () => this._windows().forEach(w => w.unminimize()) },
            { sep: true },
            { label: tr('Quit %s', name), activate: () => mine.forEach(w => w.delete(global.get_current_time())) },
        ];
    }
    _goItems() {
        let dir = (label, path) => ({ label, activate: () => Util.spawn(['xdg-open', path]) });
        let D = GLib.UserDirectory, s = d => GLib.get_user_special_dir(d) || GLib.get_home_dir();
        return [dir(tr('Home'), GLib.get_home_dir()), dir(tr('Documents'), s(D.DIRECTORY_DOCUMENTS)),
            dir(tr('Downloads'), s(D.DIRECTORY_DOWNLOAD)), dir(tr('Pictures'), s(D.DIRECTORY_PICTURES)),
            { sep: true }, dir(tr('Network'), 'network:///'), dir(tr('Trash'), 'trash:///')];
    }
    _windowItems() {
        let win = this._win;
        if (!win) return [];
        let items = [
            { label: tr('Minimize'), activate: () => win.minimize() },
            { label: tr('Zoom'), activate: () => this._spaces.toggle(win) },
            { label: tr('Full Screen'), activate: () => win.is_fullscreen() ? win.unmake_fullscreen() : win.make_fullscreen() },
            { sep: true },
        ];
        for (let w of this._appWindows())
            items.push({ label: w.get_title() || tr('Untitled'), checked: w === win,
                         activate: () => Main.activateWindow(w, global.get_current_time()) });
        return items;
    }

    // Actions requested by the keyboard
    _action(name) {
        let run = argv => Util.spawn(argv);
        let ws = global.workspace_manager.get_active_workspace();
        let now = global.get_current_time();
        let mine = this._appWindows();
        let shot = args => {
            let dir = GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_DESKTOP) || GLib.get_home_dir();
            let date = GLib.DateTime.new_now_local().format('%Y-%m-%d %H.%M.%S');
            run(['gnome-screenshot', ...args, '-f', `${dir}/${tr('Screenshot')} ${date}.png`]);
        };
        let actions = {
            'spotlight': () => run(['macmint-spotlight']),
            'launchpad': () => run(['macmint-launchpad']),
            'expo': () => Main.expo.toggle(),
            'scale': () => Main.overview.toggle(),
            'space-left': () => ws.get_neighbor(Meta.MotionDirection.LEFT).activate(now),
            'space-right': () => ws.get_neighbor(Meta.MotionDirection.RIGHT).activate(now),
            'quit': () => mine.forEach(w => w.delete(now)),
            'hide': () => mine.forEach(w => w.minimize()),
            'hide-others': () => this._windows().filter(w => !mine.includes(w)).forEach(w => w.minimize()),
            'minimize': () => this._win && this._win.minimize(),
            'fullscreen': () => this._win && this._spaces.toggle(this._win),
            'lock': () => run(['cinnamon-screensaver-command', '--lock']),
            'logout': () => this._session.save(true) || run(['cinnamon-session-quit', '--logout']),
            'force-quit': () => run(['xkill']),
            'shot-screen': () => shot([]),
            'shot-area': () => shot(['-a']),
            'shot-options': () => run(['gnome-screenshot', '-i']),
        };
        if (actions[name]) actions[name]();
    }

    _focusChanged() {
        let win = global.display.focus_window;
        this._keys.focus(win);
        if (win && win.get_window_type() === Meta.WindowType.DESKTOP) win = null;
        // Keep the app when a dialog or the Dock takes the focus
        if (win && win.is_skip_taskbar() && !win.get_transient_for()) return;
        while (win && win.get_transient_for()) win = win.get_transient_for();
        // While a menu opens, X focus is empty: change nothing
        if (!win && this._entries.some(e => e.menu.isOpen)) return;
        if (win === this._win) return;
        this._detach();
        this._win = win;
        let app = win && this._tracker.get_window_app(win);
        this._app.child.set_text(win ? (app && app.get_name()) || win.get_wm_class() || tr('Application') : tr('Desktop'));
        if (win) this._attach(win);
        this._rebuild();
    }
    _attach(win) {
        if (win.gtk_menubar_object_path && win.gtk_unique_bus_name) {
            this._backend = new GtkBackend(win, () => this._queueRebuild());
            return;
        }
        let xid = this._xid(win);
        if (!xid) return;
        let menu = this._registrar.lookup(xid);
        if (menu) {
            this._backend = new DBusMenuBackend(menu[0], menu[1], () => this._queueRebuild());
            return;
        }
        // Some GTK apps publish their menu right after they show up
        if (this._retry) Mainloop.source_remove(this._retry);
        this._retry = Mainloop.timeout_add(700, () => {
            this._retry = 0;
            if (this._win === win && !this._backend && win.gtk_menubar_object_path) {
                this._attach(win);
                this._queueRebuild();
            }
            return false;
        });
    }
    _detach() {
        if (this._backend) this._backend.destroy();
        this._backend = null;
        for (let k of ['_retry', '_rebuildId'])
            if (this[k]) { Mainloop.source_remove(this[k]); this[k] = 0; }
    }
    _queueRebuild() {
        if (this._rebuildId) return;
        this._rebuildId = Mainloop.timeout_add(120, () => { this._rebuildId = 0; this._rebuild(); return false; });
    }
    _rebuild() {
        let open = this._entries.slice(this._fixed).some(e => e.menu.isOpen);
        let top = this._backend ? this._backend.tree().filter(i => i.label && i.children) : [];
        let labels = top.map(i => i.label);
        if (this._win) labels.push(tr('Window'));
        let key = labels.join('\u0000');
        if (open || key === this._key) return;   // content is read again each time it opens
        this._key = key;
        for (let e of this._entries.splice(this._fixed)) this._drop(e);
        labels.forEach((label, index) => {
            let isWindow = index === top.length;
            this._entry(new St.Label({ text: label }), (menu, entry) => {
                if (isWindow) { this._fill(menu, this._windowItems()); return; }
                let backend = this._backend;
                let refresh = () => {
                    let item = backend && backend.tree().filter(i => i.label && i.children)[index];
                    if (item && item.label === label) this._fill(menu, item.children);
                    return item;
                };
                let item = refresh();
                if (item) backend.aboutToShow(item, () => {
                    if (this._backend === backend && menu.isOpen) refresh();
                });
            });
        });
    }
    _drop(entry) {
        this._menus.removeMenu(entry.menu);
        entry.menu.destroy();
        entry.button.destroy();
    }
    on_applet_removed_from_panel() {
        this._detach();
        this._signals.forEach(([o, id]) => o.disconnect(id));
        this._registrar.destroy();
        this._session.destroy();
        this._spaces.destroy();
        this._keys.destroy();
        this._entries.splice(0).forEach(e => this._drop(e));
    }
}
function main(metadata, orientation, panelHeight, instanceId) {
    return new MenuBarApplet(orientation, panelHeight, instanceId);
}
