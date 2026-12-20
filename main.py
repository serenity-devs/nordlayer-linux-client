#!/usr/bin/python3
import sys
import time
import os
import threading
import queue
import dbus
from dbus.mainloop.pyqt6 import DBusQtMainLoop
from PyQt6.QtCore import QEvent, QSettings, QTimer, QThread, pyqtSignal, QUrl, Qt, QProcess
from PyQt6.QtGui import QDesktopServices, QIcon
from PyQt6.QtWidgets import (QApplication,QWidget,QLabel,QPushButton,
    QProgressBar,QHBoxLayout,QMessageBox,QLineEdit)
import backend
import events
from updates import DailyCheck
from installer import LAUNCHER
from i18n import tr, set_language
from widgets import GatewayBox, Preferences, Connection, ask, help_dialog, heading, symbol, scrolling
from tray import Tray, DesktopTray, is_plasma, APP, SNI

INSTALL_URL = 'https://help.nordlayer.com/docs/installing-on-linux'
# The daemon can report a signed-in account before its gateway list is ready.
GATEWAY_RETRIES = (1000, 2000, 4000)
LABELS = {'missing':'Falta NordLayer', 'blocked':'Cliente sin permisos',
          'out':'Sin sesión','unknown':'Estado desconocido','pending':'En proceso',
          'on':'VPN conectada','off':'VPN desconectada'}

def open_sso(url):
    link = QUrl(url, QUrl.ParsingMode.StrictMode)
    if (not link.isValid() or link.scheme() != 'https' or link.host() != 'auth.nordlayer.com'
            or link.userInfo() or link.port(443) != 443 or not link.path().startswith('/')):
        return False
    return QDesktopServices.openUrl(link)


class Worker(QThread):
    prompt = pyqtSignal(int,object,str)
    loading_gateways = pyqtSignal()
    def __init__(self, func):
        super().__init__()
        self.func = func
        self.stop = threading.Event()
        self.answers = queue.Queue()

    def ask(self, kind, choices, url):
        self.prompt.emit(kind, choices, url)
        while not self.stop.is_set():
            try:
                return self.answers.get(timeout=.25)
            except queue.Empty:
                pass

    def run(self):
        try:
            self.result = self.func(self)
        except Exception:
            self.result = None

def inspect(load=False, loading=None):
    problem = backend.client_problem()
    if problem:
        return problem, None, {}
    code, output = backend.run('status')
    key = backend.state(code, output)
    rows = None
    if key in ('off','on') and load:
        if key == 'off' and loading:
            loading()
        rc, data = backend.run('gateways')
        rows = backend.gateways(data) if rc == 0 else {}
    details = backend.details(output) if key == 'on' else {}
    if key == 'unknown' and code:
        details['problem'] = problem_text(output)
    return key, rows, details

def change(action, preferred):
    key, rows, _ = inspect(action == 'connect')
    if action == 'connect' and key == 'off':
        target = backend.select_gateway(rows, preferred)
        if not target:
            return tr('Selecciona un servidor disponible antes de conectar.')
        code, output = backend.run('connect',target)
    elif action == 'disconnect' and key == 'on':
        code, output = backend.run('disconnect')
    else:
        return tr('El estado ha cambiado o no está disponible. Revisa la conexión.')
    return problem_text(output) if code else ''


def problem_text(output):
    text = output.lower()
    if 'tiempo de espera' in text or 'timed out' in text:
        return tr('NordLayer ha tardado demasiado en responder. Comprueba el estado antes de repetir la operación.')
    if backend.state(1, output) == 'out':
        return tr('La sesión ha terminado. Vuelve a iniciar sesión.')
    if 'daemon' in text or 'service unavailable' in text:
        return tr('El servicio de NordLayer no responde. Comprueba que esté en ejecución.')
    if 'network is unreachable' in text or 'no internet' in text:
        return tr('No hay conexión de red. Comprueba tu acceso a Internet.')
    return tr('NordLayer no pudo completar la operación. Revisa las políticas de tu empresa.')

class Panel(QWidget):
    def __init__(self, bus):
        super().__init__()
        self.settings = QSettings('Local','VPNTrayForNordLayer')
        set_language(self.settings.value('language', 'system'))
        self.gateways = {}
        self.key = 'unknown'
        self.details = {}
        self.job = None
        self.busy = False
        self.ready = False
        self.gateway_attempts = 0
        self.queued = None
        self.exiting = False
        self.recheck = False
        self.activity = ''
        self.signing_in = False
        self.started = None
        self.frame = 0
        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.timeout.connect(self.refresh)
        self.debounce = QTimer(self)
        self.debounce.setSingleShot(True)
        self.debounce.timeout.connect(self.recheck_state)
        self.animation = QTimer(self)
        self.animation.timeout.connect(self.animate)
        self.slow = QTimer(self)
        self.slow.setSingleShot(True)
        self.slow.timeout.connect(self.slow_query)
        self.setFixedWidth(min(508, self.screen().availableGeometry().width()-48))
        layout = self.content = scrolling(self)
        layout.setContentsMargins(24,22,24,20)
        layout.setSpacing(12)
        def label(text='',size=10):
            obj = QLabel(text)
            obj.setWordWrap(True)
            obj.setAlignment(Qt.AlignmentFlag.AlignCenter)
            obj.setStyleSheet(f'font-size:{size}pt;')
            layout.addWidget(obj)
            return obj
        def button(text, fn, box=layout):
            obj = QPushButton(text)
            obj.clicked.connect(lambda:fn())
            obj.setMinimumHeight(34)
            box.addWidget(obj)
            return obj
        def line():
            box = QHBoxLayout()
            layout.addLayout(box)
            return box
        header = line()
        self.logo = QLabel()
        header.addWidget(self.logo)
        self.title = heading('',15)
        self.title.setTextFormat(Qt.TextFormat.PlainText)
        header.addWidget(self.title,1)
        self.help = button('',lambda:help_dialog(self),header)
        self.help.setIcon(symbol('help-contents'))
        self.progress = QProgressBar()
        self.progress.setRange(0, 0)
        self.progress.setTextVisible(False)
        self.progress.setFixedHeight(5)
        layout.addWidget(self.progress)
        self.elapsed = label()
        self.elapsed.hide()
        self.connection = Connection()
        layout.addWidget(self.connection)
        self.note = label()
        self.note.setTextFormat(Qt.TextFormat.PlainText)
        self.caption = label()
        self.caption.setAlignment(Qt.AlignmentFlag.AlignLeft)
        self.servers = GatewayBox()
        self.servers.setMinimumHeight(36)
        self.servers.activated.connect(self.select)
        layout.addWidget(self.servers)
        self.power = button('', self.power_click)
        self.power.setMinimumHeight(44)
        self.power.setStyleSheet('font-weight:bold;font-size:12pt')
        row = line()
        self.account = button('',self.account_click,row)
        self.reload = button('',self.manual_refresh,row)
        self.account.setIcon(symbol('user-identity'))
        self.reload.setIcon(symbol('view-refresh'))
        self.install = button('', lambda: QDesktopServices.openUrl(QUrl(INSTALL_URL)))
        self.console = button('', self.terminal)
        self.cancel = button('',self.cancel_login)
        self.prefs = button('', self.preferences)
        self.prefs.setIcon(symbol('configure'))
        self.path = os.path.join(os.getenv('XDG_CONFIG_HOME') or os.path.expanduser('~/.config'),
                                 'autostart','vpn-tray-for-nordlayer.desktop')
        row = line()
        self.hide_button = button('',self.dismiss,row)
        self.leave = button('',self.leave_app,row)
        tray_type = Tray if is_plasma(bus) else DesktopTray
        self.tray = tray_type(bus,self.open_panel,self.toggle,self.tray_changed)
        self.daily = DailyCheck(self, self.settings, lambda text: self.tray.notify(text))
        self.retranslate(tr('Consultando NordLayer…'))
        self.refresh(True)

    def schedule(self):
        if not self.job and not self.exiting and not self.debounce.isActive():
            visible = self.isVisible() and not self.isMinimized()
            if self.retrying_gateways():
                self.timer.start(GATEWAY_RETRIES[self.gateway_attempts - 1])
            else:
                self.timer.start(1000 * events.interval(self.key, visible))

    def retrying_gateways(self):
        return self.key == 'off' and not self.ready and 0 < self.gateway_attempts <= len(GATEWAY_RETRIES)

    def loading_gateways(self):
        if self.sender() is self.job and not self.queued and not self.exiting:
            self.slow.stop()
            self.busy = True
            self.render(tr('Cargando servidores…'))

    def leave_app(self):
        self.exiting = True
        self.timer.stop()
        self.debounce.stop()
        self.hide()
        self.animation.stop()
        self.slow.stop()
        if not self.job:
            QApplication.exit(0)

    def hideEvent(self, event):
        super().hideEvent(event)
        self.schedule()

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() == QEvent.Type.WindowStateChange and hasattr(self, 'tray'):
            if self.isMinimized():
                self.schedule()
            elif not self.job:
                self.refresh()

    def system_changed(self):
        if self.exiting:
            return
        if not self.busy and not self.debounce.isActive():
            self.render(tr('Comprobando la conexión…'))
        self.timer.stop()
        if not self.debounce.isActive():
            self.debounce.start(600)

    def recheck_state(self):
        if self.job:
            self.recheck = True
        else:
            self.refresh(activity=tr('Comprobando la conexión…'))

    def slow_query(self):
        if self.job and not self.busy and not self.retrying_gateways():
            self.render(tr('Comprobando la conexión…'))

    def animate(self):
        self.frame = (self.frame + 1) % 12
        if self.started is None:
            return
        if self.tray.available or self.isVisible():
            icon = self.tray.animate(self.frame)
            self.logo.setPixmap(icon.pixmap(48,48))
        seconds = int(time.monotonic() - self.started)
        if seconds >= 6 and not self.signing_in:
            text = tr('NordLayer está tardando más de lo habitual. Tiempo transcurrido') + f' · {seconds} s'
            if self.elapsed.text() != text:
                self.elapsed.setText(text)
                self.elapsed.show()
                self.fit_content()

    def fit_content(self):
        self.content.activate()
        self.layout().activate()
        height = self.content.totalHeightForWidth(self.width()) if self.content.hasHeightForWidth() else self.content.sizeHint().height()
        self.resize(self.width(), min(height, max(160, self.screen().availableGeometry().height()-88)))

    def tray_changed(self, available):
        self.hide_button.setText(tr('Ocultar') if available else tr('Minimizar'))

    def dismiss(self):
        self.tray.check()
        if self.tray.available:
            self.hide()
        else:
            self.showMinimized()

    def closeEvent(self, event):
        event.ignore()
        self.dismiss()

    def open_panel(self):
        if self.exiting:
            return
        if hasattr(self, 'tray') and not self.job and not self.isMinimized():
            self.refresh()
        self.showNormal()
        self.raise_()
        self.activateWindow()

    def preferences(self):
        started = os.path.isfile(self.path)
        dialog = Preferences(self, self.settings, started)
        try:
            if not dialog.exec():
                return
            if started != dialog.auto.isChecked() and not self.autostart(dialog.auto.isChecked()):
                return
            language = dialog.language.currentData()
            self.settings.setValue('language', language)
            self.settings.setValue('notifications', dialog.notify.isChecked())
            self.settings.setValue('privacy', dialog.private.isChecked())
            self.settings.setValue('includeBeta', dialog.updates.beta.isChecked())
            self.settings.setValue('dailyUpdates', dialog.updates.daily.isChecked())
            self.settings.sync()
            if dialog.updates.restart:
                try:
                    os.execl(LAUNCHER, LAUNCHER)
                except OSError:
                    QMessageBox.warning(self, tr("Actualizar ahora"), tr("Vuelve a abrir la aplicación para usar la nueva versión."))
            self.daily.check()
            set_language(language)
            self.retranslate()
        finally:
            dialog.deleteLater()

    def retranslate(self, activity=''):
        self.setWindowTitle(tr('Bandeja VPN para NordLayer'))
        self.help.setText(tr('Ayuda'))
        self.help.setShortcut('F1')
        self.help.setToolTip(tr('Cómo usar el icono de la bandeja (F1)'))
        self.caption.setText(tr('Servidor para la próxima conexión'))
        self.servers.setAccessibleName(self.caption.text())
        self.servers.setPlaceholderText(tr('Selecciona un servidor…'))
        self.reload.setText(tr('Actualizar'))
        self.console.setText(tr('Iniciar sesión en la terminal'))
        self.cancel.setText(tr('Cancelar inicio de sesión'))
        self.install.setText(tr('Guía oficial de instalación'))
        self.leave.setText(tr('Salir de la app'))
        self.prefs.setText(tr('Preferencias'))
        for key, title, _ in self.connection.fields:
            self.connection.rows[key][1].setText(tr(title))
        self.populate_servers(self.gateways)
        self.render(activity)

    def autostart(self, enable):
        try:
            if enable:
                os.makedirs(os.path.dirname(self.path), exist_ok=True)
                with open(self.path,'x') as f:
                    f.write('[Desktop Entry]\nType=Application\nName=VPN Tray for NordLayer\nName[es]=Bandeja VPN para NordLayer\nExec=/usr/bin/vpn-tray-for-nordlayer --hidden\nIcon=vpn-tray-for-nordlayer\n')
            elif os.path.isfile(self.path):
                os.unlink(self.path)
        except OSError:
            QMessageBox.warning(self,tr('Inicio automático'),tr('No se pudo actualizar el inicio automático.'))

            return False
        return True

    def render(self, activity=''):
        # Change visibility and geometry together before Qt paints the next frame.
        self.setUpdatesEnabled(False)
        try:
            self.render_state(activity)
            self.fit_content()
        finally:
            self.setUpdatesEnabled(True)

    def render_state(self, activity):
        key = self.key
        if self.retrying_gateways() and not activity:
            activity = tr('Cargando servidores…')
        busy = self.busy or self.retrying_gateways() or (bool(activity) and not self.job)
        self.activity = activity
        active = busy or key == 'pending'
        self.progress.setVisible(active)
        if active and not self.animation.isActive():
            self.started = time.monotonic()
            self.animation.start(125)
        elif not active:
            self.animation.stop()
            self.started = None
            self.elapsed.hide()
            self.elapsed.clear()
        title = activity or tr(LABELS[key])
        summary = [self.details.get(k) for k in ('gateway','protocol')]
        tip = ' · '.join(filter(None,[title]+summary)) if not activity else title
        indicator = 'unknown' if key in ('missing','blocked') else key
        icon = self.tray.update('pending' if activity else indicator,tip)
        self.tray_changed(self.tray.available)
        visible = self.details if key=='on' else {}
        if self.settings.value('privacy', False, type=bool):
            visible = {k:v for k,v in visible.items() if k in ('gateway','protocol')}
        self.connection.display(visible)
        self.prefs.setEnabled(not busy)
        self.setWindowIcon(icon)
        self.logo.setPixmap(icon.pixmap(48,48))
        self.title.setText(title)
        logged = key in ('on','off')
        self.servers.setVisible(logged)
        self.caption.setVisible(logged)
        self.servers.setEnabled(not busy)
        self.power.setVisible(logged)
        self.power.setIcon(symbol('network-disconnect' if key=='on' else 'network-connect'))
        self.power.setText(tr('Desconectar') if key=='on' else tr('Conectar'))
        self.power.setEnabled(not busy and (key=='on' or bool(self.servers.currentData())))
        self.account.setText(tr('Cerrar sesión') if logged else tr('Iniciar sesión'))
        usable = key not in ('missing','blocked')
        self.account.setVisible(usable)
        self.install.setVisible(not usable)
        self.account.setEnabled(usable and not busy and key!='pending')
        self.reload.setEnabled(not busy)
        signing_in = self.signing_in
        self.console.setVisible(usable and not logged and not busy and key!='pending')
        self.cancel.setVisible(signing_in)
        self.leave.setEnabled(not self.busy)
        msg = {'missing':tr('Instala el cliente oficial de NordLayer y pulsa Actualizar.'),
               'blocked':tr('No se puede ejecutar /usr/bin/nordlayer. Revisa los permisos del cliente.'),
               'unknown':tr('Comprueba nordlayer status en la terminal. No se cambiará la VPN sin conocer su estado.'),
               'pending':tr('Esperando a NordLayer…')}.get(key,'')
        if key == 'unknown' and self.details.get('problem'):
            msg = self.details['problem']
        if key=='off' and not busy and not self.servers.currentData():
            if not self.servers.count():
                msg = tr('No se han podido leer los servidores.')
            elif self.settings.value('server',''):
                msg = tr('El servidor guardado ya no está disponible. Elige otro.')
            else:
                msg = tr('Elige un servidor. Se recordará para próximas conexiones.')
        # Keep a line of breathing room above the sign-in buttons.
        self.note.setText(msg)
        self.note.setMinimumHeight(self.note.fontMetrics().height() if key == 'out' else 0)
        self.note.setVisible(key == 'out' or (bool(msg) and not busy))

    def populate_servers(self, rows):
        self.gateways = rows
        box = self.servers
        box.clear()
        groups = [('private',tr('Privados'),tr('Privado')), ('shared',tr('Compartidos'),tr('Compartido')),
                  ('',tr('Otros servidores'),tr('Otro'))]
        for section, title, tag in groups:
            entries = [(name, key) for key,(name,group) in rows.items() if group == section]
            if not entries:
                continue
            box.addItem(f'{title} ({len(entries)})')
            header = box.model().item(box.count()-1)
            font = header.font()
            font.setBold(True)
            header.setFont(font)
            header.setFlags(Qt.ItemFlag.NoItemFlags)
            for name,key in sorted(entries, key=lambda pair: pair[0].casefold()):
                box.addItem(f'{name} · {tag}', key)
                box.setItemData(box.count()-1, key, Qt.ItemDataRole.ToolTipRole)
        preferred = backend.select_gateway(rows, self.settings.value('server',''))
        box.setCurrentIndex(box.findData(preferred) if preferred else -1)

    def select(self,index):
        key = self.servers.itemData(index)
        if not key:
            return
        self.settings.setValue('server', key)
        self.settings.sync()
        self.render(self.activity)

    def work(self,func,done,activity='', *, keep_busy=False):
        if self.exiting:
            return
        if self.job:
            # One foreground action may follow a background poll. Never run two
            # CLI commands at once or replay a second click.
            if activity and not self.busy:
                self.queued = (func, done, activity)
                self.busy = True
                self.render(activity)
            return
        self.timer.stop()
        self.debounce.stop()
        job = self.job = Worker(func)
        self.busy = bool(activity) or keep_busy
        if activity:
            self.render(activity)
        elif not keep_busy:
            self.slow.start(3000)

        def finish():
            self.slow.stop()
            self.job = None
            self.busy = False
            job.deleteLater()
            if self.exiting:
                QApplication.exit(0)
                return
            if self.queued:
                command, self.queued = self.queued, None
                self.work(*command)
                return
            if self.recheck and done == self.receive:
                self.recheck = False
                self.refresh(True, tr('Comprobando la conexión…'))
                return
            done(job.result)
            self.schedule()
        job.loading_gateways.connect(self.loading_gateways)
        job.prompt.connect(self.prompt)
        job.finished.connect(finish)
        job.start()

    def manual_refresh(self):
        self.refresh(True, tr('Actualizando servidores…') if self.key in ('on','off')
                     else tr('Consultando NordLayer…'))

    def refresh(self, force=False, activity=''):
        self.tray.check()
        self.read_status(force, activity)

    def read_status(self, force=False, activity='', *, keep_busy=False):
        first = not self.ready and self.gateway_attempts == 0
        load = force or not self.ready
        self.work(lambda job: inspect(load, job.loading_gateways.emit if first else None),
                  self.receive, activity, keep_busy=keep_busy)

    def receive(self,result):
        key, rows, details = result or ('unknown',None,{})
        changed = details != self.details
        self.details = details
        old = self.key
        self.key = key
        if key in ('unknown','out','missing','blocked'):
            self.ready = False
            self.gateways = {}
            self.servers.clear()
        if key != 'off' or rows:
            self.gateway_attempts = 0
        elif rows is not None:
            # Only give a new session the short retry window.
            limit = len(GATEWAY_RETRIES) + 1
            self.gateway_attempts = limit if self.ready else min(self.gateway_attempts + 1, limit)
        if rows is not None:
            self.ready = bool(rows)
            self.populate_servers(rows)
        if old in ('on','off','pending') and key in ('on','off','out') and old!=key:
            if self.settings.value('notifications', True, type=bool):
                self.tray.notify(tr(LABELS[key]))
        if changed or old!=key or rows is not None or self.title.text()!=tr(LABELS[key]):
            self.render()

    def complete(self,error):
        # Refresh before displaying the final state, avoiding a stale intermediate frame.
        if self.signing_in:
            self.ready = False
            self.gateway_attempts = 0
        self.signing_in = False
        self.recheck = False
        self.debounce.stop()
        self.read_status(keep_busy=True)
        if error or error is None:
            self.open_panel()
            QMessageBox.warning(self,tr('Bandeja VPN para NordLayer'),error or tr('No se pudo completar la operación.'))

    def toggle(self):
        if self.busy or self.retrying_gateways() or QApplication.activeModalWidget():
            return
        if self.key == 'off' and not self.servers.currentData():
            self.open_panel()
            self.servers.setFocus()
            if self.servers.count():
                self.servers.showPopup()
            else:
                self.refresh(True)
            return
        if self.key not in ('on','off'):
            self.open_panel()
            self.refresh(True)
        else:
            self.power_click()

    def power_click(self):
        self.request('disconnect' if self.key=='on' else 'connect')

    def request(self,action):
        preferred = self.servers.currentData()
        if action == 'connect':
            name = self.gateways.get(preferred, ('', ''))[0]
            text = tr('Conectando con {server}…').format(server=name)
        else:
            text = tr('Desconectando la VPN…')
        self.work(lambda _:change(action,preferred),self.complete,text)

    def terminal(self):
        command = backend.terminal_command()
        if not command or not QProcess.startDetached(*command)[0]:
            QMessageBox.warning(self,tr('Bandeja VPN para NordLayer'),tr('Ejecuta nordlayer login en tu terminal.'))

    def account_click(self):
        if self.busy:
            return
        if self.key in ('on','off'):
            confirm = QMessageBox(QMessageBox.Icon.Question, tr('¿Cerrar sesión?'),
                                  tr('¿Cerrar tu sesión de NordLayer? Se puede interrumpir la VPN.'), parent=self)
            logout = confirm.addButton(tr('Cerrar sesión'), QMessageBox.ButtonRole.AcceptRole)
            cancel = confirm.addButton(tr('Cancelar'), QMessageBox.ButtonRole.RejectRole)
            confirm.setDefaultButton(cancel)
            confirm.exec()
            accepted = confirm.clickedButton() == logout
            confirm.deleteLater()
            if accepted:
                def logout(_):
                    if inspect()[0] not in ('on', 'off'):
                        return tr('El estado ha cambiado o no está disponible. Revisa la conexión.')
                    return tr('No se pudo cerrar la sesión.') if backend.run('logout')[0] else ''
                self.work(logout, self.complete, tr('Cerrando sesión…'))
            return
        org,ok = ask(self,tr('Identificador de la organización'))
        if ok and org.strip():
            def authenticate(worker):
                if inspect()[0] not in ('out', 'unknown'):
                    return tr('El estado ha cambiado o no está disponible. Revisa la conexión.')
                if worker.stop.is_set():
                    return ''
                success = backend.login(org.strip(),worker.ask,worker.stop)
                return '' if success or worker.stop.is_set() else tr('No se completó el acceso. Prueba el inicio de sesión en la terminal.')
            self.signing_in = True
            self.work(authenticate,self.complete,tr('Iniciando sesión…'))

    def cancel_login(self):
        if self.queued and self.signing_in:
            self.queued = None
            self.busy = self.signing_in = False
            self.render()
        elif self.job and self.signing_in:
            self.job.stop.set()

    def prompt(self, kind, choices, url):
        job = self.job
        if not job or job.stop.is_set():
            return
        if kind==0:
            title,index = backend.choice_dialog(choices)
            translations = {'Email and password':tr('Correo y contraseña'),
                            'Authenticator app':tr('Aplicación de autenticación'),
                            'Recovery code':tr('Código de recuperación'),
                            'Enable authentication with SMS':tr('Activar autenticación por SMS'),
                            'Skip for now':tr('Omitir por ahora')}
            items = [f'{n} · {translations.get(name,name)}' for n,name in choices]
            value,ok = ask(self,tr(title),items=items,index=index)
            value = value.split(' ')[0]
        elif kind==4:
            self.render(tr('Esperando autenticación en el navegador…'))
            ok = open_sso(url)
            value = ''
        else:
            mode = QLineEdit.EchoMode.Normal if kind==1 else QLineEdit.EchoMode.Password
            value,ok = ask(self,{1:tr('Correo electrónico'),2:tr('Contraseña'),3:tr('Código de verificación')}[kind],mode)
        if not ok:
            job.stop.set()
        job.answers.put(value if ok else None)

if __name__=='__main__':
    if os.geteuid() == 0:
        sys.exit('Run VPN Tray for NordLayer as your desktop user, without sudo.')
    DBusQtMainLoop(set_as_default=True)
    app = QApplication(sys.argv)
    app.setApplicationName('vpn-tray-for-nordlayer')
    app.setQuitOnLastWindowClosed(False)
    app.setDesktopFileName('vpn-tray-for-nordlayer')
    bus = dbus.SessionBus()
    if bus.request_name(APP,dbus.bus.NAME_FLAG_DO_NOT_QUEUE)!=dbus.bus.REQUEST_NAME_REPLY_PRIMARY_OWNER:
        bus.get_object(APP,'/StatusNotifierItem').Activate(0,0,dbus_interface=SNI)
        sys.exit(0)
    panel = Panel(bus)
    panel.events = events.SystemEvents(panel, panel.system_changed)
    if '--hidden' not in sys.argv or (not panel.tray.plasma and not panel.tray.available):
        panel.open_panel()
    sys.exit(app.exec())
