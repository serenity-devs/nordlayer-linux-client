"""Offline RC regressions. Use private buses and synthetic CLI output only."""
import os
import tempfile
import threading
import time
from unittest.mock import Mock, patch

import dbus
from dbus.mainloop.pyqt6 import DBusQtMainLoop
from PyQt6.QtCore import QTimer
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication, QSystemTrayIcon

import backend
import events
import main

assert os.environ['QT_QPA_PLATFORM'] == 'offscreen'
tmp = tempfile.TemporaryDirectory()
os.environ.update(XDG_CONFIG_HOME=tmp.name, XDG_CURRENT_DESKTOP='GNOME')
DBusQtMainLoop(set_as_default=True)
app = QApplication([])
app.setQuitOnLastWindowClosed(False)
bus = dbus.SessionBus()


def wait(predicate):
    end = time.monotonic() + 8
    while not predicate():
        QTest.qWait(15)
        assert time.monotonic() < end


for key, seconds in dict(on=15, off=30, pending=2, out=30, missing=120, blocked=120).items():
    assert events.interval(key, False) == seconds
    assert events.interval(key, True) == (8 if key in ('on','off') else seconds)
assert backend.state(0, 'VPN: Connected\nCurrent network: Logged Out\nGateway: Please login') == 'on'
assert backend.state(1, 'Error: Not logged in') == 'out'
assert backend.gateways('Shared gateways:\nName/Country │ ID │\nIndonesia │ id │') == {'id':('Indonesia','shared')}
assert main.problem_text('timed out') != main.problem_text('daemon unavailable')

changed = Mock()
with patch('events.dbus.SystemBus', side_effect=dbus.DBusException('denied')):
    denied = events.SystemEvents(app, changed)
    assert denied.retry.isActive()
    denied.retry.stop()
# Exercise real owner watches and subscriptions without accessing the system bus.
with patch('events.dbus.SystemBus', return_value=bus):
    watcher = events.SystemEvents(app, changed)
    wait(lambda: list(watcher.owners.values()) == ['', ''])
    assert not watcher.signals
    for service in (events.NM, events.LOGIN):
        bus.request_name(service)
        wait(lambda: service in watcher.signals)
    changed.reset_mock()
    watcher.network(events.NM, {'Version':'test'}, [])
    watcher.sleep(True)
    changed.assert_not_called()
    watcher.network(events.NM, {'PrimaryConnection':'demo'}, [])
    watcher.sleep(False)
    assert changed.call_count == 2
    for service in (events.NM, events.LOGIN):
        bus.release_name(service)
        wait(lambda: service not in watcher.signals)
        bus.request_name(service)
        wait(lambda: service in watcher.signals)

backend.CLI = '/usr/bin/true'
backend.run = Mock(return_value=(0, 'Login: Logged out'))
QSystemTrayIcon.isSystemTrayAvailable = lambda: False
panel = main.Panel(bus)
panel.show()
wait(lambda: panel.job is None)
assert panel.key == 'out'
assert panel.timer.interval() == 30000
assert not panel.note.text() and panel.note.isVisible()
assert panel.note.height() >= panel.note.fontMetrics().height()
panel.receive(('pending', None, {}))
panel.schedule()
assert panel.timer.interval() == 2000 and panel.animation.isActive()
panel.receive(('out', None, {}))
panel.schedule()
gate = threading.Event()


def poll(*args):
    assert gate.wait(5)
    return 0,'Login: Logged out'


with patch.object(backend,'run',side_effect=poll), patch.object(main,'ask',return_value=('org',True)), \
        patch.object(backend,'login',return_value=True) as login:
    panel.refresh()
    assert not panel.animation.isActive()
    panel.account.click()
    assert panel.busy and panel.queued and panel.progress.isVisible()
    panel.cancel.click()
    gate.set()
    wait(lambda: panel.job is None)
    login.assert_not_called()
    gate.clear()
    panel.refresh()
    panel.account.click()
    gate.set()
    wait(lambda: panel.job is None)
    login.assert_called_once()

backend.run.reset_mock()
for _ in range(4):
    panel.system_changed()
assert panel.animation.isActive()
panel.animate()
assert not panel.logo.pixmap().isNull()
wait(lambda: not panel.debounce.isActive() and panel.job is None)
assert backend.run.call_count == 1
assert not panel.animation.isActive()
panel.receive(('on',{'office':('Office','private')},{'gateway':'Office'}))
gate.clear()
commands = []


def connected(*args):
    commands.append(args[0])
    if len(commands) == 1:
        assert gate.wait(5)
    return 0, 'VPN: Connected' if 'disconnect' not in commands else 'VPN: Not Connected'


with patch.object(backend,'run',side_effect=connected):
    panel.refresh()
    panel.power.click()
    panel.power.click()
    assert panel.busy and panel.progress.isVisible() and panel.animation.isActive()
    panel.started -= 8
    panel.animate()
    assert panel.elapsed.isVisible()
    gate.set()
    wait(lambda: panel.job is None)
    assert commands == ['status','status','disconnect','status'], commands
    assert not panel.animation.isActive() and not panel.elapsed.isVisible()
    assert panel.key == 'off'

# A new session may appear before the daemon has populated its gateways.
panel.receive(('out', None, {}))
gate.clear()
loading = threading.Event()
answers = iter([(0, ''), (1, 'not ready'), (0, 'Private gateways:\nOffice │ office │')])
def first_list(command):
    if command == 'status':
        return 0, 'VPN: Not Connected'
    assert command == 'gateways'
    loading.set()
    assert gate.wait(5)
    return next(answers)


with patch.object(backend,'run',side_effect=first_list):
    panel.signing_in = True
    panel.complete('')
    wait(lambda: loading.is_set() and panel.title.text() == main.tr('Cargando servidores…'))
    assert panel.progress.isVisible() and not panel.note.text()
    gate.set()
    for delay in main.GATEWAY_RETRIES[:2]:
        wait(lambda: panel.job is None)
        assert panel.animation.isActive() and panel.progress.isVisible()
        assert panel.timer.interval() == delay and not panel.note.text()
        assert not panel.power.isEnabled()
        panel.timer.timeout.emit()
    wait(lambda: panel.job is None)
    assert panel.ready and not panel.animation.isActive()
    assert panel.servers.findData('office') >= 0

panel.receive(('out', None, {}))
for delay in main.GATEWAY_RETRIES:
    panel.receive(('off', {}, {}))
    panel.schedule()
    assert panel.timer.interval() == delay and not panel.note.text()
panel.receive(('off', {}, {}))
panel.schedule()
assert not panel.animation.isActive() and panel.timer.interval() == 8000
assert panel.note.isVisible() and panel.note.text() == main.tr('No se han podido leer los servidores.')
panel.receive(('off', {'office':('Office','private')}, {}))
panel.receive(('off', {}, {}))
assert not panel.retrying_gateways() and panel.note.isVisible()
panel.receive(('out', None, {}))
assert not panel.note.text() and not panel.retrying_gateways()

# Explicit exit, unlike the usual window close, must end even without a tray.
gate.clear()
backend.run = poll
panel.refresh()
QTimer.singleShot(10,panel.leave.click)
QTimer.singleShot(80,gate.set)
QTimer.singleShot(3000,lambda:app.exit(9))
assert app.exec() == 0
print('Intervalos, eventos opcionales, recuperación, prioridades, actividad y salida correctos')
