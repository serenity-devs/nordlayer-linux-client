import os
from functools import lru_cache
import dbus
import dbus.service
from PyQt6.QtGui import QIcon, QImage, QPainter, QColor, QPen
from PyQt6.QtWidgets import QMenu, QSystemTrayIcon
from i18n import tr

SNI = 'org.kde.StatusNotifierItem'
WATCH = 'org.kde.StatusNotifierWatcher'
PROPS = 'org.freedesktop.DBus.Properties'
APP = 'io.github.serenity_devs.nordlayer_linux_client'
ROOT = os.path.dirname(os.path.abspath(__file__))

def is_plasma(bus):
    desktops = os.environ.get('XDG_CURRENT_DESKTOP', '').upper().split(':')
    return 'KDE' in desktops or bus.name_has_owner('org.kde.plasmashell')


@lru_cache(maxsize=12)
def working_icon(frame):
    # Rotate an arc inside the shield. The shield remains legible at 22 pixels.
    pix = QIcon(f'{ROOT}/pending.svg').pixmap(64, 64)
    pix.setDevicePixelRatio(1)
    painter = QPainter(pix)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(QPen(QColor('#ffbe55'), 2))
    painter.setBrush(QColor('#ffbe55'))
    painter.drawEllipse(15, 13, 34, 34)
    painter.setPen(QPen(QColor('#142334'), 5))
    painter.drawArc(19, 17, 26, 26, (90 - frame * 30) * 16, 255 * 16)
    painter.end()
    return QIcon(pix)


class Notifier(dbus.service.Object):
    def animate(self, frame):
        icon = working_icon(frame)
        if self.available:
            if self.plasma:
                self.props['IconPixmap'] = self.pixels(icon)
                self.NewIcon()
            else:
                self.icon.setIcon(icon)
        return icon

    def notify(self, message):
        try:
            owner = self.bus.get_name_owner('org.freedesktop.Notifications')
        except dbus.DBusException:
            return
        obj = self.bus.get_object(owner,'/org/freedesktop/Notifications',introspect=False)
        obj.Notify(tr('Bandeja VPN para NordLayer'), dbus.UInt32(0),'vpn-tray-for-nordlayer',tr('Bandeja VPN para NordLayer'),
                   message,dbus.Array([],signature='s'),dbus.Dictionary({},signature='sv'),4000,
                   dbus_interface='org.freedesktop.Notifications',
                   reply_handler=lambda n: None,error_handler=lambda err: None)


class Tray(Notifier):
    """Keep the original StatusNotifierItem and click bindings on Plasma."""
    plasma = True

    def __init__(self, bus, panel, toggle, on_availability):
        self.bus, self.panel, self.toggle = bus, panel, toggle
        self.on_availability = on_availability
        self.available = False
        self.owner = None
        self.props = dict(Category='Communications', Id='vpn-tray-for-nordlayer',
                          Title=tr('Bandeja VPN para NordLayer'), Status='Active',
                          WindowId=dbus.UInt32(0), ItemIsMenu=False,
                          Menu=dbus.ObjectPath('/NO_DBUSMENU'), IconName='',
                          AttentionIconName='', OverlayIconName='', IconThemePath='')
        super().__init__(bus, '/StatusNotifierItem')
        self.watcher = bus.watch_name_owner(WATCH, self.register)

    def register(self, owner):
        self.owner = owner
        self.available = False
        self.on_availability(False)
        if not owner:
            self.panel()
            return

        def registered():
            if owner == self.owner:
                self.available = True
                self.on_availability(True)

        def failed(error):
            if owner == self.owner:
                self.panel()

        watcher = self.bus.get_object(owner, '/StatusNotifierWatcher', introspect=False)
        watcher.RegisterStatusNotifierItem(APP, dbus_interface=WATCH,
            reply_handler=registered, error_handler=failed, timeout=4)

    def check(self):
        pass  # The D-Bus watcher reports changes.

    @staticmethod
    def pixels(icon):
        pixels = dbus.Array([], signature='(iiay)')
        for n in (22,32,48,64):
            img = icon.pixmap(n,n).toImage().convertToFormat(QImage.Format.Format_RGBA8888)
            data = img.constBits().asstring(img.sizeInBytes())
            argb = bytearray(len(data))
            for j in range(4):
                argb[j::4] = data[(j+3)%4::4]
            pixels.append((img.width(), img.height(), dbus.ByteArray(bytes(argb))))
        return pixels

    def update(self, key, title):
        icon = QIcon(f'{ROOT}/{key}.svg')
        pixels = self.pixels(icon)
        self.props.update(Title=tr('Bandeja VPN para NordLayer'), IconPixmap=pixels, ToolTip=dbus.Struct(('',pixels,tr('Bandeja VPN para NordLayer'),title),
                          signature='sa(iiay)ss'))
        self.NewIcon()
        self.NewToolTip()
        return icon

    @dbus.service.method(PROPS, in_signature='s', out_signature='a{sv}')
    def GetAll(self, interface):
        return self.props

    @dbus.service.method(PROPS, in_signature='ss', out_signature='v')
    def Get(self, interface, name):
        return self.props[name]

    @dbus.service.method(SNI, in_signature='ii')
    def Activate(self,x,y):
        self.panel()

    @dbus.service.method(SNI, in_signature='ii')
    def SecondaryActivate(self,x,y):
        self.panel()

    @dbus.service.method(SNI, in_signature='ii', sender_keyword='sender')
    def ContextMenu(self,x,y,sender=None):
        # Only accept a connection change from the local Plasma shell.
        try:
            shell = self.bus.get_name_owner('org.kde.plasmashell')
        except dbus.DBusException:
            return
        if shell == sender:
            self.toggle()

    @dbus.service.signal(SNI)
    def NewIcon(self): pass

    @dbus.service.signal(SNI)
    def NewToolTip(self): pass

class DesktopTray(Notifier):
    """Qt integration for indicator menus and traditional system trays."""
    plasma = False

    def __init__(self, bus, panel, toggle, on_availability):
        super().__init__(bus, '/StatusNotifierItem')
        self.bus = bus
        self.panel = panel
        self.on_availability = on_availability
        self.available = False
        self.icon = QSystemTrayIcon()
        self.menu = QMenu()
        self.open_action = self.menu.addAction('')
        self.open_action.triggered.connect(panel)
        self.power = self.menu.addAction('')
        self.power.triggered.connect(toggle)
        self.icon.setContextMenu(self.menu)
        self.icon.activated.connect(self.activated)

    @dbus.service.method(SNI, in_signature='ii')
    def Activate(self, x, y):
        # A second launch should always restore the original window.
        self.panel()

    def activated(self, reason):
        reasons = QSystemTrayIcon.ActivationReason
        if reason in (reasons.Trigger, reasons.MiddleClick, reasons.DoubleClick):
            self.panel()

    def check(self):
        present = QSystemTrayIcon.isSystemTrayAvailable()
        if present != self.available:
            self.available = present
            self.icon.setVisible(present)
            self.on_availability(present)
            if not present:
                self.panel()

    def update(self, key, title):
        icon = QIcon(f'{ROOT}/{key}.svg')
        self.icon.setIcon(icon)
        self.icon.setToolTip(title)
        self.open_action.setText(tr('Abrir el panel'))
        self.power.setText(tr('Desconectar') if key == 'on' else tr('Conectar'))
        self.power.setVisible(key in ('on','off'))
        self.check()
        return icon
