"""Fetch only the matching release asset. Delegate installation to PackageKit."""
import releases
from pathlib import Path
import platform
import re
import subprocess
import tempfile

import dbus
from PyQt6.QtCore import QObject, QTimer, pyqtSignal

NAME = 'vpn-tray-for-nordlayer'
ROOT = Path('/usr/lib') / NAME
LAUNCHER = '/usr/bin/' + NAME
SERVICE = 'org.freedesktop.PackageKit'
MAX_PACKAGE = 16 * 1024 * 1024


def package_format():
    try:
        system = platform.freedesktop_os_release()['ID']
    except (OSError, KeyError):
        return None
    if system in ('ubuntu', 'debian'):
        return 'deb'
    if system in ('fedora', 'opensuse-tumbleweed'):
        return 'rpm'
    return None


def asset_for(release, tag):
    fmt = package_format()
    if not fmt or not re.fullmatch(r'v[0-9]+\.[0-9]+\.[0-9]+', tag):
        return None
    version = tag[1:]
    name = (f'{NAME}_{version}_all.deb' if fmt == 'deb'
            else f'{NAME}-{version}-1.noarch.rpm')
    return file_asset(release, name, MAX_PACKAGE)

def file_asset(release, name, limit):
    assets = release.get('assets')
    if not isinstance(assets, list):
        return None
    matches = [a for a in assets if isinstance(a, dict) and a.get('name') == name]
    if len(matches) != 1:
        return None
    digest, size = matches[0].get('digest'), matches[0].get('size')
    if (isinstance(digest, str) and re.fullmatch('sha256:[a-f0-9]{64}', digest)
            and type(size) is int and 0 < size <= limit):
        return name, digest[7:], size
    return None


def valid_package(path, version):
    if path.suffix == '.deb':
        args = ['/usr/bin/dpkg-deb', '-f', str(path), 'Package', 'Version', 'Architecture']
        expected = f'Package: {NAME}\nVersion: {version}\nArchitecture: all'
    else:
        args = ['/usr/bin/rpm', '-qp', '--qf', '%{NAME} %{VERSION} %{RELEASE} %{ARCH}', str(path)]
        expected = f'{NAME} {version} 1 noarch'
    try:
        output = subprocess.check_output(args, timeout=5, stderr=subprocess.DEVNULL)
        return output.strip() == expected.encode()
    except (OSError, subprocess.SubprocessError):
        return False


class Installation(QObject):
    finished = pyqtSignal(bool)

    def __init__(self, parent):
        super().__init__(parent)
        self.directory = None
        self.match = None
        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.timeout.connect(self.failed)

    def start(self, data, asset, version):
        name = asset[0]
        if not releases.matches(data, asset):
            return False
        self.completed = False
        self.version = version
        try:
            self.directory = tempfile.TemporaryDirectory(prefix='vpn-tray-', dir='/tmp')
            path = Path(self.directory.name) / name
            path.write_bytes(data)
            if not valid_package(path, version):
                self.directory.cleanup()
                self.directory = None
                return False
            self.path = str(path)
            self.timer.start(600000)
            self.bus = dbus.SystemBus()
            manager = self.bus.get_object(SERVICE, '/org/freedesktop/PackageKit', introspect=False)
            manager.CreateTransaction(dbus_interface=SERVICE, reply_handler=self.created,
                                      error_handler=self.failed)
        except (OSError, dbus.DBusException):
            self.failed()
        return True

    def created(self, path):
        if not self.directory:
            return
        try:
            obj = self.bus.get_object(SERVICE, path, introspect=False)
            self.transaction = dbus.Interface(obj, SERVICE + '.Transaction')
            self.match = self.transaction.connect_to_signal('Finished', self.complete)
            self.transaction.SetHints(dbus.Array(['interactive=true'], signature='s'),
                                      reply_handler=self.install, error_handler=self.failed)
        except dbus.DBusException:
            self.failed()

    def install(self):
        if not self.directory:
            return
        try:
            self.transaction.InstallFiles(dbus.UInt64(0), dbus.Array([self.path], signature='s'),
                                          reply_handler=lambda: None, error_handler=self.failed,
                                          timeout=600)
        except dbus.DBusException:
            self.failed()

    def failed(self, error=None):
        self.complete(0, 0)

    def complete(self, status, runtime):
        if self.completed:
            return
        self.completed = True
        self.timer.stop()
        if self.match:
            self.match.remove()
            self.match = None
        if self.directory:
            self.directory.cleanup()
            self.directory = None
        try:
            success = status == 1 and (ROOT / 'VERSION').read_text().strip() == self.version
        except OSError:
            success = False
        self.finished.emit(success)
