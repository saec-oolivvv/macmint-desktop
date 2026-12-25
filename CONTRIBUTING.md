# Contributing

Bug reports, translations and code are welcome, in English or in French.

## Add a language

1. Copy `package/usr/share/macmint-desktop/locale/fr.json` to your language code, for example `de.json`.
2. Translate the text on the right of each line. Keep `%s` and the tags as they are.
3. Run `python3 tests/test_translations.py`.

## Where things are

| Path | Role |
| --- | --- |
| `package/usr/bin/macmint-desktop` | Settings window and command line |
| `package/usr/lib/macmint-desktop/core.py` | Applies every setting, and undoes it |
| `package/usr/lib/macmint-desktop/keymap.py` | Keyboard rules, without input or output |
| `package/usr/lib/macmint-desktop/keyd.py` | Keyboard service |
| `package/usr/lib/macmint-desktop/update.py` | Signed updates |
| `package/usr/share/cinnamon/applets/` | Menu bar, control centre and search button |

One rule matters more than the others: **a setting is only written with `core.put()`**, which remembers the old value. This is what makes the way back exact.

## Test

```bash
for t in tests/test_*.py; do python3 "$t"; done
./build.sh
```

`test_update.py` needs `openssl` and `dpkg-dev`.
