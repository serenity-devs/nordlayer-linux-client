#!/bin/sh
set -eu
# Shared payload for both package formats. Run from the source directory.
base=${1:?missing staging directory}/usr
install -d "$base/lib/vpn-tray-for-nordlayer" "$base/bin"
install -m 644 VERSION on.svg off.svg pending.svg unknown.svg out.svg backend.py events.py main.py tray.py widgets.py installer.py releases.py release-key.gpg release-key.txt updates.py i18n.py "$base/lib/vpn-tray-for-nordlayer/"
printf '%s\n' '#!/bin/sh' 'exec /usr/bin/python3 -EsB /usr/lib/vpn-tray-for-nordlayer/main.py "$@"' > "$base/bin/vpn-tray-for-nordlayer"
chmod 755 "$base/bin/vpn-tray-for-nordlayer"
install -Dm644 on.svg "$base/share/icons/hicolor/scalable/apps/vpn-tray-for-nordlayer.svg"
install -Dm644 vpn-tray-for-nordlayer.desktop "$base/share/applications/vpn-tray-for-nordlayer.desktop"
install -Dm644 README.md "$base/share/doc/vpn-tray-for-nordlayer/README.md"
doc=$base/share/doc/vpn-tray-for-nordlayer
install -Dm644 packaging/copyright "$doc/copyright"
install -Dm644 release-key.gpg "$doc/release-key.gpg"
install -Dm644 LICENSE "$doc/LICENSE"
install -Dm644 LICENSES/CC0-1.0.txt "$doc/LICENSES/CC0-1.0.txt"
install -d "$doc/docs/screenshots" "$base/share/metainfo"
install -m644 docs/*.md "$doc/docs/"
install -m644 docs/screenshots/*.png "$doc/docs/screenshots/"
install -m644 packaging/*.metainfo.xml "$base/share/metainfo/"
