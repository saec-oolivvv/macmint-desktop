"""Translations: English in the code, one JSON file per language in /usr/share/macmint-desktop/locale."""
import json
import os

FOLDER = os.environ.get("MACMINT_LOCALE_DIR", "/usr/share/macmint-desktop/locale")


def language():
    for name in ("LANGUAGE", "LC_ALL", "LC_MESSAGES", "LANG"):
        value = os.environ.get(name, "").split(":")[0]
        if value:
            return value[:2].lower()
    return "en"


def load(code):
    try:
        with open(os.path.join(FOLDER, code + ".json"), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


_CATALOG = load(language())


def _(text):
    return _CATALOG.get(text, text)
