#!/bin/bash
# Publishes a signed version: tests, build, signature, tag and GitHub release.
# Usage: tools/release.sh [--dry-run]       Key: MACMINT_SIGNING_KEY, or the MintMail one by default.
set -euo pipefail
cd "$(dirname "$0")/.."
DRY=${1:-}
KEY=${MACMINT_SIGNING_KEY:-$HOME/.config/mintmail-release/signing.key}
PUB=package/usr/share/macmint-desktop/update-pubkey.pem
VERSION=$(cat VERSION)
DEB=macmint-desktop_${VERSION}_all.deb
[ -f "$KEY" ] || { echo "Signing key not found: $KEY"; exit 1; }
[ -z "$(git status --porcelain)" ] || { echo "Commit your changes first."; git status --short; exit 1; }
git fetch -q --tags
! git rev-parse -q --verify "refs/tags/v$VERSION" >/dev/null || { echo "v$VERSION already exists: change VERSION and CHANGELOG.md."; exit 1; }
for t in tests/test_*.py; do python3 "$t"; done
./build.sh
dpkg-deb --fsys-tarfile "$DEB" | tar -xO ./usr/share/macmint-desktop/update-pubkey.pem | cmp -s - "$PUB" || { echo "Wrong public key in the package."; exit 1; }
openssl dgst -sha256 -sign "$KEY" -out "$DEB.sig" "$DEB"
openssl dgst -sha256 -verify "$PUB" -signature "$DEB.sig" "$DEB" | grep -q "Verified OK" || { rm -f "$DEB.sig"; echo "The signature does not match $PUB."; exit 1; }
sha256sum "$DEB" > SHA256SUMS
[ "$DRY" != --dry-run ] || { echo "Dry run: $DEB is ready and signed, nothing was published."; exit 0; }
NOTES=$(awk -v v="$VERSION" '$0 == "## " v {on=1; next} /^## / {on=0} on && /^- /' CHANGELOG.md)
git tag -a "v$VERSION" -m "MacMint $VERSION"
git push origin HEAD "v$VERSION"
gh release create "v$VERSION" "$DEB" "$DEB.sig" SHA256SUMS --title "MacMint $VERSION" --notes "$NOTES

**Install:** download \`$DEB\`, then \`sudo apt install ./$DEB\`. From 1.2.0, MacMint updates itself."
echo "Published: v$VERSION"
