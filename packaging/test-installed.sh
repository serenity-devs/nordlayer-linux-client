#!/bin/sh
# Only run in a disposable CI container with the tests and packages in /trial.
set -eu
test -f /.dockerenv
cd /trial
. /etc/os-release
name=vpn-tray-for-nordlayer
case "$ID" in
    ubuntu|debian)
        export DEBIAN_FRONTEND=noninteractive
        apt-get update -qq
        apt-get install -y --no-install-recommends ./*.deb dbus-daemon fonts-dejavu-core
        ;;
    fedora)
        dnf -y install --setopt=install_weak_deps=False ./*.rpm dbus-daemon dejavu-sans-fonts
        ;;
    opensuse-tumbleweed)
        zypper -n install --no-recommends --allow-unsigned-rpm ./*.rpm dbus-1-daemon dejavu-fonts
        ;;
    *) exit 1 ;;
esac
test -x "/usr/bin/$name"
export PYTHONPATH="/usr/lib/$name"
# No source modules in /trial. Exercise the installed files.
python3 -B - "$1" <<'PY'
import sys, sysconfig, pathlib, main
arch = sysconfig.get_config_var('MULTIARCH').split('-')[0]
expected = {'amd64':'x86_64', '386':'i386', 'arm64':'aarch64', 'arm/v7':'arm'}
assert arch == expected[sys.argv[1]], arch
assert pathlib.Path(main.__file__).parent == pathlib.Path('/usr/lib/vpn-tray-for-nordlayer')
import installer, updates
import releases
assert releases.KEY.is_file() and len(releases.POLICY.read_text().split()) == 3
assert any(pathlib.Path('/usr/bin', exe).is_file() for exe in ('gpgv', 'gpgv2'))
package, = pathlib.Path('/trial').glob('*.' + installer.package_format())
assert installer.valid_package(package, updates.VERSION)
assert not installer.valid_package(package, updates.VERSION + '.1')
print('Python', sys.version, arch)
PY
./test.sh
case "$ID" in
    ubuntu|debian) apt-get remove -y "$name" ;;
    fedora) dnf remove -y "$name" ;;
    opensuse-tumbleweed) zypper -n remove "$name" ;;
esac
test ! -e "/usr/bin/$name"
test ! -e "/usr/lib/$name/main.py"
echo "OK: $ID $1"
