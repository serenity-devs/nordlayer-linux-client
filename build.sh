#!/bin/sh
set -eu
umask 022
cd "$(dirname "$0")"
version=$(cat VERSION)
dpkg --validate-version "$version"
stage=$(mktemp -d)
trap 'rm -rf "$stage"' EXIT
sh packaging/install.sh "$stage"
mkdir "$stage/DEBIAN"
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
Depends: gpgv, python3 (>= 3.10), python3-pyqt6, python3-dbus, python3-dbus.mainloop.pyqt6, python3-pexpect, qt6-qpa-plugins, qt6-svg-plugins | libqt6svg6 (<< 6.7.2-5~)
Recommends: qt6-wayland, packagekit
Suggests: nordlayer (>= 3.5), x-terminal-emulator
Description: Unofficial desktop tray controller for the NordLayer Linux client
 Uses the installed CLI and leaves VPN configuration under NordLayer control.
CONTROL
chmod 755 "$stage"
mkdir -p dist
dpkg-deb --root-owner-group --build "$stage" "dist/vpn-tray-for-nordlayer_${version}_all.deb"
