const Applet = imports.ui.applet;
const PopupMenu = imports.ui.popupMenu;
const Util = imports.misc.util;
const Gio = imports.gi.Gio;
const GLib = imports.gi.GLib;
const St = imports.gi.St;
const Cvc = imports.gi.Cvc;
imports.searchPath.push('/usr/share/macmint-desktop');
const { tr } = imports.macmintI18n;

const POWER = ['org.cinnamon.SettingsDaemon.Power', '/org/cinnamon/SettingsDaemon/Power',
               'org.cinnamon.SettingsDaemon.Power.Screen'];

function run(argv, callback) {
    try {
        let p = Gio.Subprocess.new(argv, Gio.SubprocessFlags.STDOUT_PIPE | Gio.SubprocessFlags.STDERR_SILENCE);
        p.communicate_utf8_async(null, null, (proc, res) => {
            let out = null;
            try {
                let r = proc.communicate_utf8_finish(res);
                if (proc.get_successful()) out = r[1];
            } catch (e) { global.logError(e); }
            if (callback) callback(out);
        });
    } catch (e) { if (callback) callback(null); }   // missing tool
}

function settingWithKey(schemaId, key) {
    let schema = Gio.SettingsSchemaSource.get_default().lookup(schemaId, true);
    return schema && schema.has_key(key) ? new Gio.Settings({ schema_id: schemaId }) : null;
}

class IconSlider extends PopupMenu.PopupSliderMenuItem {
    constructor(iconName, onChange) {
        super(0);
        this.removeActor(this._slider);
        this.addActor(new St.Icon({ icon_name: iconName, icon_type: St.IconType.SYMBOLIC, icon_size: 16 }), { span: 0 });
        this.addActor(this._slider, { span: -1, expand: true });
        this.connect('value-changed', (s, v) => onChange(v));
    }
}

class ControlApplet extends Applet.IconApplet {
    constructor(orientation, panelHeight, instanceId) {
        super(orientation, panelHeight, instanceId);
        this.set_applet_icon_symbolic_name('macmint-control');
        this.set_applet_tooltip(tr('Control Centre'));
        this.menuManager = new PopupMenu.PopupMenuManager(this);
        this.menu = new Applet.AppletPopupMenu(this, orientation);
        this.menuManager.addMenu(this.menu);

        this._wifi = this._toggle('Wi-Fi', 'network-wireless',
            on => run(['nmcli', 'radio', 'wifi', on ? 'on' : 'off']));
        this._bt = this._toggle('Bluetooth', 'bluetooth-active',
            on => run(['rfkill', on ? 'unblock' : 'block', 'bluetooth']));
        this._netLine = new PopupMenu.PopupSeparatorMenuItem();
        this.menu.addMenuItem(this._netLine);

        this._iface = new Gio.Settings({ schema_id: 'org.cinnamon.desktop.interface' });
        this._dark = this._toggle(tr('Dark Mode'), 'weather-clear-night',
            on => Util.spawn(['macmint-desktop', on ? '--dark' : '--light']));
        this._notif = new Gio.Settings({ schema_id: 'org.cinnamon.desktop.notifications' });
        this._dnd = this._toggle(tr('Do Not Disturb'), 'notifications-disabled',
            on => this._notif.set_boolean('display-notifications', !on));
        this._night = settingWithKey('org.cinnamon.settings-daemon.plugins.color', 'night-light-enabled');
        if (this._night)
            this._nightItem = this._toggle(tr('Night Light'), 'night-light',
                on => this._night.set_boolean('night-light-enabled', on));
        this.menu.addMenuItem(new PopupMenu.PopupSeparatorMenuItem());

        this._bright = new IconSlider('display-brightness', v => this._setBrightness(v));
        this._bright.actor.hide();
        this.menu.addMenuItem(this._bright);
        this._volume = new IconSlider('audio-volume-high', v => this._setVolume(v));
        this.menu.addMenuItem(this._volume);
        this._slideLine = new PopupMenu.PopupSeparatorMenuItem();
        this.menu.addMenuItem(this._slideLine);

        this._action(tr('Capture an area'), 'applets-screenshooter', ['gnome-screenshot', '-a', '-i']);
        this._action(tr('System Settings…'), 'preferences-system', ['cinnamon-settings']);
        this._action(tr('MacMint Settings…'), 'macmint-logo', ['macmint-desktop']);

        this._mixer = new Cvc.MixerControl({ name: 'MacMint' });
        this._mixer.open();
        this.menu.connect('open-state-changed', (m, open) => { if (open) this._refresh(); });
    }

    _toggle(label, icon, onToggle) {
        let item = new PopupMenu.PopupSwitchIconMenuItem(label, false, icon, St.IconType.SYMBOLIC);
        item.connect('toggled', (i, state) => onToggle(state));
        this.menu.addMenuItem(item);
        return item;
    }
    _action(label, icon, argv) {
        let item = new PopupMenu.PopupIconMenuItem(label, icon, St.IconType.SYMBOLIC);
        item.connect('activate', () => Util.spawn(argv));
        this.menu.addMenuItem(item);
    }
    _refresh() {
        this._dark.setToggleState(this._iface.get_string('gtk-theme').toLowerCase().includes('dark'));
        this._dnd.setToggleState(!this._notif.get_boolean('display-notifications'));
        if (this._nightItem) this._nightItem.setToggleState(this._night.get_boolean('night-light-enabled'));
        run(['nmcli', '-t', '-f', 'WIFI-HW,WIFI', 'radio'], out => {
            let f = (out || '').trim().split(':');
            this._wifi.actor.visible = out !== null && f[0] !== 'missing';
            this._wifi.setToggleState(f[1] === 'enabled');
            this._lines();
        });
        run(['rfkill', '-rn', '-o', 'SOFT', 'list', 'bluetooth'], out => {
            let lines = (out || '').trim();
            this._bt.actor.visible = lines !== '';
            this._bt.setToggleState(lines !== '' && !/(^|\s)blocked/.test(lines));
            this._lines();
        });
        let sink = this._mixer.get_default_sink();
        this._volume.actor.visible = !!sink;
        if (sink) this._volume.setValue(sink.is_muted ? 0 : sink.volume / this._mixer.get_vol_max_norm());
        Gio.DBus.session.call(...POWER, 'GetPercentage', null, null, Gio.DBusCallFlags.NONE, 2000, null, (c, r) => {
            try {
                this._bright.setValue(c.call_finish(r).deep_unpack()[0] / 100);
                this._bright.actor.show();
            } catch (e) { this._bright.actor.hide(); }   // this screen has no brightness control
            this._lines();
        });
    }
    // No separator around a group that is entirely hidden (no Wi-Fi, no sound card…)
    _lines() {
        this._netLine.actor.visible = this._wifi.actor.visible || this._bt.actor.visible;
        this._slideLine.actor.visible = this._bright.actor.visible || this._volume.actor.visible;
    }
    _setBrightness(v) {
        Gio.DBus.session.call(...POWER, 'SetPercentage', new GLib.Variant('(u)', [Math.max(1, Math.round(v * 100))]),
            null, Gio.DBusCallFlags.NONE, 2000, null, null);
    }
    _setVolume(v) {
        let sink = this._mixer.get_default_sink();
        if (!sink) return;
        sink.volume = v * this._mixer.get_vol_max_norm();
        sink.push_volume();
        if (sink.is_muted !== (v === 0)) sink.change_is_muted(v === 0);
    }
    on_applet_clicked() { this.menu.toggle(); }
    on_applet_removed_from_panel() { this._mixer.close(); this.menu.destroy(); }
}
function main(metadata, orientation, panelHeight, instanceId) {
    return new ControlApplet(orientation, panelHeight, instanceId);
}
