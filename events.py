"""Optional system signals. Only the NordLayer CLI can confirm VPN state."""
import dbus
from PyQt6.QtCore import QObject, QTimer

NM = 'org.freedesktop.NetworkManager'
LOGIN = 'org.freedesktop.login1'
PROPS = 'org.freedesktop.DBus.Properties'


def interval(key, visible):
    if key == 'pending':
        return 2
    if key in ('missing', 'blocked'):
        return 120
    if key in ('out', 'unknown'):
        return 30
    return 8 if visible else (15 if key == 'on' else 30)


class SystemEvents(QObject):
    def __init__(self, parent, changed):
        super().__init__(parent)
        self.changed = changed
        self.bus = None
        self.owners = {}
        self.watches = []
        self.signals = {}
        self.retry = QTimer(self)
        self.retry.setInterval(60000)
        self.retry.timeout.connect(self.connect_bus)
        self.connect_bus()

    def connect_bus(self):
        try:
            if self.bus is None or not self.bus.get_is_connected():
                self.signals.clear()
                self.watches.clear()
                self.owners.clear()
                self.bus = dbus.SystemBus(private=True)
                self.bus.call_on_disconnection(self.disconnected)
            for service in (NM, LOGIN):
                if service not in self.owners:
                    self.owners[service] = None
                    try:
                        watch = self.bus.watch_name_owner(
                            service, lambda owner, s=service: self.owner_changed(s, owner))
                        self.watches.append(watch)
                    except (dbus.DBusException, OSError):
                        self.owners.pop(service, None)
                        self.retry.start()
                elif self.owners[service] and service not in self.signals:
                    self.subscribe(service)
            if len(self.owners) == 2 and all(not v or s in self.signals for s,v in self.owners.items()):
                self.retry.stop()
        except (dbus.DBusException, OSError):
            self.retry.start()

    def disconnected(self, bus):
        self.retry.start()

    def owner_changed(self, service, owner):
        old = self.owners.get(service)
        self.owners[service] = owner
        match = self.signals.pop(service, None)
        if match:
            try:
                match.remove()
            except (dbus.DBusException, OSError):
                pass
        if owner:
            self.subscribe(service)
        if old is not None and owner != old:
            self.changed()

    def subscribe(self, service):
        try:
            if service == NM:
                match = self.bus.add_signal_receiver(
                    self.network, 'PropertiesChanged', PROPS, self.owners[NM],
                    '/org/freedesktop/NetworkManager', arg0=NM)
            else:
                match = self.bus.add_signal_receiver(
                    self.sleep, 'PrepareForSleep', LOGIN + '.Manager', self.owners[LOGIN],
                    '/org/freedesktop/login1')
            self.signals[service] = match
        except (dbus.DBusException, OSError):
            self.retry.start()

    def network(self, interface, properties, invalidated):
        if interface == NM and {'PrimaryConnection', 'State', 'Connectivity'}.intersection(
                set(properties).union(invalidated)):
            self.changed()

    def sleep(self, starting):
        if not starting:
            self.changed()
