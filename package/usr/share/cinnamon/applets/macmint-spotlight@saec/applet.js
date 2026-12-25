const Applet = imports.ui.applet;
const Util = imports.misc.util;
imports.searchPath.push('/usr/share/macmint-desktop');
const { tr } = imports.macmintI18n;

class SpotlightApplet extends Applet.IconApplet {
    constructor(orientation, panelHeight, instanceId) {
        super(orientation, panelHeight, instanceId);
        this.set_applet_icon_symbolic_name('edit-find');
        this.set_applet_tooltip(tr('Search'));
    }
    on_applet_clicked() { Util.spawnCommandLine('macmint-spotlight'); }
}
function main(metadata, orientation, panelHeight, instanceId) {
    return new SpotlightApplet(orientation, panelHeight, instanceId);
}
