"""Simulate the desktop's tray capability without running the VPN client."""
import os
import tempfile
import time
from pathlib import Path
from unittest.mock import patch
import dbus
from dbus.mainloop.pyqt6 import DBusQtMainLoop
from PyQt6.QtWidgets import QApplication, QSystemTrayIcon
from PyQt6.QtTest import QTest
import backend
import main
import tray

assert os.environ.get('QT_QPA_PLATFORM') == 'offscreen'
tmp = tempfile.TemporaryDirectory()
os.environ.update(XDG_CONFIG_HOME=tmp.name, XDG_CURRENT_DESKTOP='ubuntu:GNOME')
DBusQtMainLoop(set_as_default=True)
app = QApplication([])
app.setQuitOnLastWindowClosed(False)
bus = dbus.SessionBus()
assert not bus.name_has_owner('org.kde.plasmashell')
bus.request_name(tray.APP)
backend.CLI = str(Path(tmp.name)/'absent')
backend.run = lambda *args: (_ for _ in ()).throw(AssertionError('unexpected command'))
main.QSettings('Local','VPNTrayForNordLayer').setValue('language','en')


def wait(predicate):
    end = time.monotonic() + 3
    while not predicate():
        QTest.qWait(15)
        assert time.monotonic() < end


with patch.object(QSystemTrayIcon, 'isSystemTrayAvailable', return_value=False) as available:
    panel = main.Panel(bus)
    panel.timer.stop()
    panel.open_panel()
    wait(lambda:panel.job is None)
    icon = panel.tray
    assert not icon.plasma and not icon.available
    assert panel.key == 'missing' and panel.title.text() == 'NordLayer not installed'
    assert panel.hide_button.text()=='Minimize' and not icon.power.isVisible()
    panel.close()
    assert panel.isMinimized() and panel.isVisible()
    bus.get_object(tray.APP,'/StatusNotifierItem',introspect=False).Activate(
        0,0,dbus_interface=tray.SNI,reply_handler=lambda:None,error_handler=print)
    wait(lambda:not panel.isMinimized())
    available.return_value=True
    icon.check()
    assert icon.available and panel.hide_button.text()=='Hide'
    panel.close()
    assert not panel.isVisible()
    icon.open_action.trigger()
    assert panel.isVisible()
    wait(lambda:panel.job is None)
    panel.render('Working')
    panel.animate()
    assert not panel.tray.icon.icon().isNull()
    panel.render()
    panel.receive(('off',{'demo':('Example','private')},{}))
    assert icon.power.text()=='Connect' and icon.power.isVisible()
    panel.request=lambda action: actions.append(action)
    actions=[]
    panel.servers.setCurrentIndex(1)
    icon.power.trigger()
    assert actions==['connect']
    panel.receive(('on',None,{'gateway':'Example'}))
    assert icon.power.text()=='Disconnect'
    icon.power.trigger()
    assert actions==['connect','disconnect']
    panel.dismiss()
    assert not panel.isVisible()
    available.return_value=False
    icon.check()
    assert panel.isVisible() and not panel.isMinimized()
    assert panel.hide_button.text()=='Minimize'
    for desktop in ['XFCE','X-Cinnamon','GNOME','LXQt']:
        os.environ['XDG_CURRENT_DESKTOP']=desktop
        assert not tray.is_plasma(bus)
    os.environ['XDG_CURRENT_DESKTOP']='KDE'
    assert tray.is_plasma(bus)
print('Menú Qt, restauración, cierre sin bandeja y pérdida de la bandeja correctos')
