#!/bin/sh
# Full public-release gate. A missing project URL must fail this check.
set -eu
cd "$(dirname "$0")"
version=$(cat VERSION)
deb="dist/vpn-tray-for-nordlayer_${version}_all.deb"
tree=$(mktemp -d)
trap 'rm -rf "$tree"' EXIT
dpkg-deb -x "$deb" "$tree"
test "$(dpkg-deb -f "$deb" Version)" = "$version"
test "$(cat "$tree/usr/lib/vpn-tray-for-nordlayer/VERSION")" = "$version"
desktop-file-validate "$tree/usr/share/applications/vpn-tray-for-nordlayer.desktop"
cmp release-key.gpg "$tree/usr/share/doc/vpn-tray-for-nordlayer/release-key.gpg"
cmp LICENSE "$tree/usr/share/doc/vpn-tray-for-nordlayer/LICENSE"
cmp LICENSES/CC0-1.0.txt "$tree/usr/share/doc/vpn-tray-for-nordlayer/LICENSES/CC0-1.0.txt"
for file in main.py events.py backend.py tray.py widgets.py installer.py releases.py release-key.gpg release-key.txt updates.py i18n.py; do
    cmp "$file" "$tree/usr/lib/vpn-tray-for-nordlayer/$file"
done
appstreamcli validate-tree --no-net --strict "$tree"
/usr/bin/python3 - "$tree" <<'PY'
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

base = Path(sys.argv[1]) / 'usr/share'
metadata, = (base / 'metainfo').glob('*.metainfo.xml')
root = ET.parse(metadata).getroot()
assert metadata.name == root.findtext('id') + '.metainfo.xml'
assert root.find('releases/release').get('version') == Path('VERSION').read_text().strip()
assert (base / 'applications' / root.findtext('launchable')).is_file()
repo = 'serenity-devs/nordlayer-linux-client'
assert root.findtext("url[@type='homepage']") == 'https://github.com/' + repo
images = root.findall('screenshots/screenshot/image')
assert len(images) >= 4
for image in images:
    prefix = f'https://raw.githubusercontent.com/{repo}/main/'
    assert image.text.startswith(prefix)
    path = Path(image.text.removeprefix(prefix))
    assert path.parent == Path('docs/screenshots')
    assert path.read_bytes() == (base / 'doc/vpn-tray-for-nordlayer' / path).read_bytes()
PY
if dpkg-deb -f "$deb" Maintainer | grep -q 'localhost.invalid' || grep -q 'org.local.vpntrayfornordlayer' packaging/*.metainfo.xml; then
    echo "Faltan el mantenedor público o el identificador definitivo." >&2
    exit 1
fi
if [ "${1:-}" = --rpm ]; then
    package="dist/vpn-tray-for-nordlayer-$version-1.noarch.rpm"
    test "$(rpm -qp --qf '%{NAME}-%{VERSION}-%{RELEASE}.%{ARCH}' "$package")" = "vpn-tray-for-nordlayer-$version-1.noarch"
    mkdir "$tree/rpm"
    rpm2cpio "$package" > "$tree/payload.cpio"
    (cd "$tree/rpm" && cpio -idm --quiet --no-absolute-filenames < ../payload.cpio)
    diff -qr "$tree/usr" "$tree/rpm/usr"
    test -x "$tree/rpm/usr/bin/vpn-tray-for-nordlayer"
fi
