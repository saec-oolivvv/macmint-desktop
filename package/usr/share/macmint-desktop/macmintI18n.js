// Translations shared by the applets: English in the code, one JSON file per language.
const GLib = imports.gi.GLib;
const ByteArray = imports.byteArray;

const FOLDER = '/usr/share/macmint-desktop/locale';

function load() {
    let code = (GLib.get_language_names()[0] || 'en').slice(0, 2).toLowerCase();
    try { return JSON.parse(ByteArray.toString(GLib.file_get_contents(`${FOLDER}/${code}.json`)[1])); }
    catch (e) { return {}; }        // no file for this language: English
}

const CATALOG = load();

// tr('Quit %s', name)
var tr = (text, value) => {
    let found = CATALOG[text] || text;
    return value === undefined ? found : found.replace('%s', () => value);
};
