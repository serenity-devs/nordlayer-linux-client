"""Private D-Bus double. Never call the host installer."""
import hashlib
from pathlib import Path
import tempfile
from unittest.mock import patch

import dbus
import dbus.service
from dbus.mainloop.pyqt6 import DBusQtMainLoop
from PyQt6.QtCore import QCoreApplication, QEventLoop, QTimer
import installer

DBusQtMainLoop(set_as_default=True)
app = QCoreApplication([])
bus = dbus.SessionBus()
service = installer.SERVICE
transaction = service + '.Transaction'
bus.request_name(service)
base = '/org/freedesktop/PackageKit'
payload = b'unit test'
asset = ('test.deb', hashlib.sha256(payload).hexdigest(), len(payload))


class FakeManager(dbus.service.Object):
    @dbus.service.method(service, in_signature='', out_signature='o')
    def CreateTransaction(self):
        return base + '/test'


class FakeTransaction(dbus.service.Object):
    @dbus.service.method(transaction, in_signature='as')
    def SetHints(self, hints):
        assert list(hints) == ['interactive=true']

    @dbus.service.method(transaction, in_signature='tas')
    def InstallFiles(self, flags, paths):
        assert flags == 0 and len(paths) == 1
        self.path = Path(paths[0])
        assert self.path.read_bytes() == payload
        assert self.path.parent.stat().st_mode & 0o077 == 0
        self.Finished(self.status, 1)

    @dbus.service.signal(transaction, signature='uu')
    def Finished(self, status, runtime):
        pass


manager = FakeManager(bus, base)
fake = FakeTransaction(bus, base + '/test')
with tempfile.TemporaryDirectory() as d, patch('installer.ROOT', Path(d)), \
        patch('installer.dbus.SystemBus', return_value=bus), patch('installer.valid_package', return_value=True):
    for status, installed, expected in [(3, '0.6.1', False), (1, '0.6.0', False), (1, '0.6.1', True)]:
        fake.status = status
        (Path(d) / 'VERSION').write_text(installed)
        op = installer.Installation(app)
        results = []
        loop = QEventLoop()
        op.finished.connect(results.append)
        op.finished.connect(loop.quit)
        assert op.start(payload, asset, '0.6.1')
        QTimer.singleShot(5000, loop.quit)
        loop.exec()
        assert results == [expected] and not fake.path.exists()
print('PackageKit simulado, rechazo, versión instalada y limpieza correctos')
