// Relie la session au service clavier : il reçoit le type d'application active
// et la disposition, et renvoie les actions à exécuter.
const Main = imports.ui.main;
const Mainloop = imports.mainloop;
const Util = imports.misc.util;
const Gio = imports.gi.Gio;
const GLib = imports.gi.GLib;
const Gdk = imports.gi.Gdk;

const SOCKET = '/run/macmint/keys.sock';
const CLASSES = {
    terminal: /terminal|tilix|konsole|xterm|kitty|alacritty|terminator|guake|tilda|wezterm|shellmint/i,
    files: /^(nemo|nautilus|org\.gnome\.nautilus|thunar|caja)/i,
    browser: /firefox|chrom|brave|vivaldi|opera|edge|librewolf/i,
    raw: /virtualbox|virt-manager|remmina|vmware|rustdesk|anydesk|teamviewer|xfreerdp|virt-viewer/i,
};

function modeFor(win) {
    let name = win ? `${win.get_wm_class() || ''}` : '';
    for (let mode of ['raw', 'terminal', 'files', 'browser'])
        if (CLASSES[mode].test(name)) return mode;
    return 'app';
}

function layoutCodes() {
    let codes = {};
    let keymap = Gdk.Keymap.get_for_display(Gdk.Display.get_default());
    for (let name of ['q', 'h', 'm', 'f', 'i', 'u', 'period']) {
        let [ok, keys] = keymap.get_entries_for_keyval(Gdk.keyval_from_name(name));
        if (!ok || !keys.length) continue;
        let best = keys.slice().sort((a, b) => a.group - b.group || a.level - b.level)[0];
        codes[name] = best.keycode - 8;     // X décale les codes du noyau de 8
    }
    return codes;
}

var Keys = class {
    constructor(settings, onAction) {
        this._settings = settings;
        this._onAction = onAction;
        this._mode = 'app';
        this._setting = settings.connect('changed::keyboard', () => this._update());
        this._keymap = Gdk.Keymap.get_for_display(Gdk.Display.get_default());
        this._layout = this._keymap.connect('keys-changed', () => this._send({ codes: layoutCodes() }));
        this._update();
    }
    _update() {
        if (this._settings.get_boolean('keyboard')) this._connect();
        else this._close();
    }
    _connect() {
        if (this._connection || this._pending) return;
        this._pending = true;
        new Gio.SocketClient().connect_async(Gio.UnixSocketAddress.new(SOCKET), null, (client, res) => {
            this._pending = false;
            let connection = null;
            try { connection = client.connect_finish(res); } catch (e) { /* service pas encore prêt */ }
            if (this._dead || !this._settings.get_boolean('keyboard')) {
                if (connection) connection.close(null);
                return;
            }
            if (!connection) { this._retry(); return; }
            this._connection = connection;
            this._input = new Gio.DataInputStream({ base_stream: connection.get_input_stream() });
            this._send({ mode: this._mode, codes: layoutCodes() });
            this._read();
        });
    }
    _retry() {
        if (this._timer || this._dead) return;
        this._timer = Mainloop.timeout_add_seconds(5, () => { this._timer = 0; this._update(); return false; });
    }
    _read() {
        let input = this._input;
        input.read_line_async(GLib.PRIORITY_HIGH, null, (stream, res) => {
            let line = null;
            try { line = stream.read_line_finish_utf8(res)[0]; } catch (e) { /* connexion fermée */ }
            if (this._dead || input !== this._input) return;
            if (line === null) {
                this._close();
                if (!this._paused) this._retry();
                return;
            }
            if (line === 'paused') {
                this._paused = true;
                Main.notify('MacMint', 'Raccourcis Mac en pause. Réactivez-les dans Réglages MacMint.');
                this._settings.set_boolean('keyboard', false);
                this._paused = false;
                return;
            }
            if (line === 'busy') {
                if (!this._warned) Main.notify('MacMint', "Un clavier est déjà géré par un autre programme : ses raccourcis n'ont pas été modifiés.");
                this._warned = true;
            } else {
                try { this._onAction(line); } catch (e) { global.logError(e); }
            }
            this._read();
        });
    }
    _send(message) {
        if (!this._connection) return;
        try { this._connection.get_output_stream().write_all(`${JSON.stringify(message)}\n`, null); }
        catch (e) { this._close(); this._retry(); }
    }
    focus(win) {
        let mode = modeFor(win);
        if (mode === this._mode) return;
        this._mode = mode;
        this._send({ mode });
    }
    _close() {
        let connection = this._connection;
        this._connection = this._input = null;
        if (connection) try { connection.close(null); } catch (e) { /* déjà fermée */ }
    }
    destroy() {
        this._dead = true;
        if (this._timer) Mainloop.source_remove(this._timer);
        this._settings.disconnect(this._setting);
        this._keymap.disconnect(this._layout);
        this._close();
    }
};
