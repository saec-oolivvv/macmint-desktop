# Security

## Report a problem

Please do not open a public issue. Use **Security → Report a vulnerability** on this repository, or write to contact@saec.me. Say which version you use (`macmint-desktop --version`) and how to reproduce the problem.

Only the latest version receives fixes. With automatic updates on, you get them within a day.

## What runs as administrator

| Program | Why | Limits |
| --- | --- | --- |
| `keyd.py` | Translates key presses everywhere on the desktop | No network, no capabilities, no access to your files; only serves the active local session |
| `update.py` | Installs new versions | Fixed GitHub address, HTTPS only, RSA signature checked before the package is read, never installs an older version |

Everything else runs as your own user.

## Check a package yourself

```bash
openssl dgst -sha256 -verify package/usr/share/macmint-desktop/update-pubkey.pem \
  -signature macmint-desktop_X.Y.Z_all.deb.sig macmint-desktop_X.Y.Z_all.deb
```
