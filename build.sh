#!/bin/sh
set -eu
umask 022
cd "$(dirname "$0")"
version=$(cat VERSION)
dpkg --validate-version "$version"
stage=$(mktemp -d)
trap 'rm -rf "$stage"' EXIT
base=$stage/usr
install -d "$stage/DEBIAN" "$base/lib/vpn-tray-for-nordlayer" "$base/bin"
install -m 644 VERSION on.svg off.svg pending.svg unknown.svg out.svg backend.py main.py tray.py widgets.py updates.py i18n.py "$base/lib/vpn-tray-for-nordlayer/"
printf '%s\n' '#!/bin/sh' 'exec /usr/bin/python3 -EsB /usr/lib/vpn-tray-for-nordlayer/main.py "$@"' > "$base/bin/vpn-tray-for-nordlayer"
chmod 755 "$base/bin/vpn-tray-for-nordlayer"
install -Dm644 on.svg "$base/share/icons/hicolor/scalable/apps/vpn-tray-for-nordlayer.svg"
install -Dm644 vpn-tray-for-nordlayer.desktop "$base/share/applications/vpn-tray-for-nordlayer.desktop"
install -Dm644 README.md "$base/share/doc/vpn-tray-for-nordlayer/README.md"
doc=$base/share/doc/vpn-tray-for-nordlayer
install -Dm644 packaging/copyright "$doc/copyright"
install -Dm644 LICENSE "$doc/LICENSE"
install -Dm644 LICENSES/CC0-1.0.txt "$doc/LICENSES/CC0-1.0.txt"
install -d "$doc/docs/screenshots" "$base/share/metainfo"
install -m644 docs/*.md "$doc/docs/"
install -m644 docs/screenshots/*.png "$doc/docs/screenshots/"
install -m644 packaging/*.metainfo.xml "$base/share/metainfo/"
cat > "$stage/DEBIAN/control" <<CONTROL
Package: vpn-tray-for-nordlayer
Conflicts: nordlayer-tray
Replaces: nordlayer-tray
Version: $version
Architecture: all
Section: net
Homepage: https://github.com/serenity-devs/nordlayer-linux-client
Priority: optional
Maintainer: jaimeze <vpn-tray-for-nordlayer.reflector322@silomails.com>
Depends: python3 (>= 3.10), python3-pyqt6, python3-dbus, python3-dbus.mainloop.pyqt6, python3-pexpect, qt6-qpa-plugins, qt6-svg-plugins | libqt6svg6 (<< 6.7.2-5~)
Recommends: qt6-wayland
Suggests: nordlayer (>= 3.5), x-terminal-emulator
Description: Unofficial desktop tray controller for the NordLayer Linux client
 Uses the installed CLI and leaves VPN configuration under NordLayer control.
CONTROL
chmod 755 "$stage"
mkdir -p dist
dpkg-deb --root-owner-group --build "$stage" "dist/vpn-tray-for-nordlayer_${version}_all.deb"
