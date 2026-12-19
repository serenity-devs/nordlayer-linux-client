"""Manual installation and opt-in daily release notifications."""
import json
from pathlib import Path
import re
import time

from PyQt6.QtCore import QObject, QTimer, QUrl, Qt, pyqtSignal
from PyQt6.QtGui import QDesktopServices
from PyQt6.QtNetwork import QNetworkAccessManager, QNetworkRequest, QNetworkReply
from PyQt6.QtWidgets import (QCheckBox, QFrame, QHBoxLayout, QLabel, QPushButton,
                             QProgressBar, QVBoxLayout, QMessageBox, QDialog, QPlainTextEdit, QDialogButtonBox)

import releases
from i18n import tr, language_code
from installer import Installation, asset_for, file_asset, ROOT

VERSION = Path(__file__).with_name('VERSION').read_text(encoding='ascii').strip()
REPO = 'serenity-devs/nordlayer-linux-client'
API = f'https://api.github.com/repos/{REPO}/releases?per_page=100'
LIMIT = 2 * 1024 * 1024


def latest(data, include_beta):
    releases = json.loads(data)
    if not isinstance(releases, list):
        raise ValueError
    candidates = {}
    for item in releases:
        if not isinstance(item, dict) or type(item.get('prerelease')) is not bool:
            raise ValueError
        if item.get('draft') is not False or (item['prerelease'] and not include_beta):
            continue
        tag = item.get('tag_name')
        if isinstance(tag, str) and re.fullmatch(r'v[0-9]{1,9}\.[0-9]{1,9}\.[0-9]{1,9}', tag):
            candidates[tuple(map(int, tag[1:].split('.')))] = item
    if candidates:
        number = max(candidates)
        item = candidates[number]
        return number, item['tag_name'], item['prerelease'], item


def newer(result):
    return result and result[0] > tuple(map(int, VERSION.split('.')))


def localized_notes(body, language):
    if not isinstance(body, str):
        return ''
    sections = re.split(r'^---[ \t]*$', body.replace('\r', ''), flags=re.M)
    text = sections[1 if language == 'en' else 0] if len(sections) == 2 else body
    # Plain text, with no remote images, HTML rendering or clickable release links.
    text = re.sub(r'!\[[^\]\n]*\]\([^\n]*?\)', '', text)
    text = re.sub(r'\[([^\]\n]*)\]\([^\n]*?\)', r'\1', text)
    text = re.sub(r'^#{1,6} +', '', text, flags=re.M)
    return text.replace('**', '').replace('`', '').strip()[:16000]


class Fetch(QObject):
    done = pyqtSignal(object, object)
    progress = pyqtSignal(int)

    def __init__(self, parent):
        super().__init__(parent)
        self.network = QNetworkAccessManager(self)
        self.reply = None
        self.timeout = QTimer(self)
        self.timeout.setSingleShot(True)
        self.timeout.timeout.connect(self.abort)

    def start(self, tag=None, asset=None):
        self.redirected = False
        self.asset = asset
        self.limit = asset[2] if asset else LIMIT
        self.timeout.start(60000 if asset else 12000)
        url = f'https://github.com/{REPO}/releases/download/{tag}/{asset[0]}' if asset else API
        self.request(QUrl(url))

    def request(self, url):
        request = QNetworkRequest(url)
        request.setRawHeader(b'User-Agent', b'VPN-Tray-for-NordLayer')
        request.setRawHeader(b'Accept', b'application/octet-stream' if self.asset else b'application/vnd.github+json')
        request.setAttribute(QNetworkRequest.Attribute.RedirectPolicyAttribute,
                             QNetworkRequest.RedirectPolicy.ManualRedirectPolicy)
        self.reply = self.network.get(request)
        self.reply.setReadBufferSize(self.limit + 1)
        self.reply.readyRead.connect(self.check_size)
        self.reply.finished.connect(self.finish)

    def check_size(self):
        if self.reply is None:
            return
        size = self.reply.bytesAvailable()
        if size > self.limit:
            self.abort()
        elif self.asset:
            self.progress.emit(int(100 * size / self.limit))

    def abort(self):
        if self.reply is not None:
            self.reply.abort()

    def finish(self):
        reply, self.reply = self.reply, None
        reply.deleteLater()
        status = reply.attribute(QNetworkRequest.Attribute.HttpStatusCodeAttribute)
        ok = reply.error() == QNetworkReply.NetworkError.NoError
        if ok and self.asset and not self.redirected and status in (301, 302, 303, 307, 308):
            url = reply.attribute(QNetworkRequest.Attribute.RedirectionTargetAttribute)
            if (isinstance(url, QUrl) and url.isValid() and url.scheme() == 'https'
                    and url.host() == 'release-assets.githubusercontent.com'
                    and not url.userInfo() and url.port(443) == 443):
                self.redirected = True
                self.request(url)
                return
        self.timeout.stop()
        valid = ok and status == 200 and reply.bytesAvailable() <= self.limit
        self.done.emit(status, bytes(reply.readAll()) if valid else None)


class DailyCheck(QObject):
    def __init__(self, parent, settings, notify):
        super().__init__(parent)
        self.settings = settings
        self.notify = notify
        self.fetch = Fetch(self)
        self.fetch.done.connect(self.finish)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.check)
        self.timer.start(900000)
        QTimer.singleShot(15000, self.check)

    def check(self):
        if not self.settings.value('dailyUpdates', False, type=bool):
            self.fetch.abort()
            return
        now = int(time.time())
        last = self.settings.value('lastCheck', 0, type=int)
        if self.fetch.reply is None and not 0 <= now - last < 86400:
            attempt = self.settings.value('lastAttempt', 0, type=int)
            if 0 <= now - attempt < 900:
                return
            self.settings.setValue('lastAttempt', now)
            self.settings.sync()
            self.fetch.start()

    def finish(self, status, data):
        if not data or not self.settings.value('dailyUpdates', False, type=bool):
            return
        try:
            result = latest(data, self.settings.value('includeBeta', False, type=bool))
        except (ValueError, RecursionError):
            return
        self.settings.setValue('lastCheck', int(time.time()))
        self.settings.remove('lastAttempt')
        self.settings.sync()
        if newer(result) and self.settings.value('lastNotified') != result[1]:
            self.notify(tr('Nueva versión disponible') + ' · ' + result[1] + ' · ' + tr('Preferencias'))
            self.settings.setValue('lastNotified', result[1])


class Updates(QFrame):
    def __init__(self, parent, settings, icon):
        super().__init__(parent)
        self.fetch = Fetch(self)
        self.fetch.done.connect(self.finish)
        self.dialog = parent
        self.installing = False
        self.restart = False
        parent.finished.connect(self.fetch.abort)
        self.setFrameShape(QFrame.Shape.StyledPanel)
        layout = QVBoxLayout(self)
        row = QHBoxLayout()
        version = QLabel(tr('Versión instalada') + '  ' + VERSION)
        font = version.font()
        font.setBold(True)
        version.setFont(font)
        row.addWidget(version, 1)
        self.check = QPushButton(icon, tr('Buscar actualizaciones'))
        self.check.setAutoDefault(False)
        self.check.setMinimumHeight(34)
        self.check.clicked.connect(self.start)
        row.addWidget(self.check)
        layout.addLayout(row)
        self.beta = QCheckBox(tr('Incluir versiones beta'))
        self.beta.setChecked(settings.value('includeBeta', False, type=bool))
        layout.addWidget(self.beta)
        self.daily = QCheckBox(tr('Buscar actualizaciones a diario y avisarme'))
        self.daily.setChecked(settings.value('dailyUpdates', False, type=bool))
        layout.addWidget(self.daily)
        self.message = QLabel()
        self.message.setTextFormat(Qt.TextFormat.PlainText)
        self.message.setWordWrap(True)
        layout.addWidget(self.message)
        self.bar = QProgressBar()
        self.fetch.progress.connect(self.bar.setValue)
        layout.addWidget(self.bar)
        row = QHBoxLayout()
        layout.addLayout(row)
        self.notes = QPushButton(tr('Novedades'))
        self.notes.clicked.connect(self.show_notes)
        self.open = QPushButton(tr('Ver versión en GitHub'))
        self.update_button = QPushButton(tr('Actualizar ahora'))
        for button in (self.notes, self.open, self.update_button):
            button.setAutoDefault(False)
            button.setMinimumHeight(34)
            row.addWidget(button)
        self.open.clicked.connect(self.open_release)
        self.update_button.clicked.connect(self.download)
        self.beta.toggled.connect(self.reset)
        self.reset()

    def reset(self):
        self.tag = self.asset = None
        self.notes.hide()
        self.body = ''
        self.proof = []
        self.open.hide()
        self.update_button.hide()
        self.bar.hide()
        self.message.setText(tr('Las descargas solo se inician con tu autorización.'))

    def busy(self, active):
        for control in (self.check, self.beta, self.update_button, self.open):
            control.setEnabled(not active)

    def start(self):
        if self.fetch.reply is not None:
            return
        self.reset()
        self.busy(True)
        self.message.setText(tr('Buscando actualizaciones…'))
        self.fetch.start()

    def finish(self, status, data):
        if self.fetch.asset:
            self.downloaded(data)
            return
        self.busy(False)
        if status in (403, 429):
            self.message.setText(tr('GitHub ha limitado las consultas. Inténtalo más tarde.'))
            return
        try:
            result = latest(data or b'', self.beta.isChecked())
        except (ValueError, RecursionError):
            self.message.setText(tr('No se pudo consultar GitHub. Vuelve a intentarlo.'))
            return
        if result is None:
            text = tr('No hay versiones publicadas.') if self.beta.isChecked() else tr('Aún no hay versiones estables publicadas.')
        elif not newer(result):
            text = tr('No hay una versión más reciente.')
        else:
            _, self.tag, beta, release = result
            text = tr('Nueva versión disponible') + ' · ' + self.tag + (' (beta)' if beta else '')
            self.open.show()
            self.body = localized_notes(release.get('body'), language_code())
            self.notes.setVisible(bool(self.body))
            self.asset = asset_for(release, self.tag)
            self.proof = [file_asset(release, 'SHA256SUMS', 4096),
                          file_asset(release, 'SHA256SUMS.asc', 16384)]
            if self.asset:
                text += f' · {self.asset[2] / 1024:.1f} KiB'
            if not all(self.proof):
                text += '\n' + tr('Falta la firma o la lista de sumas. Actualización bloqueada.')
            elif self.asset and Path(__file__).resolve().parent == ROOT:
                self.update_button.show()
            else:
                text += '\n' + tr('Instalación manual desde GitHub.')
        self.message.setText(text)

    def show_notes(self):
        dialog = QDialog(self)
        dialog.setWindowTitle(tr('Novedades') + ' · ' + self.tag)
        layout = QVBoxLayout(dialog)
        text = QPlainTextEdit()
        text.setReadOnly(True)
        text.setPlainText(self.body)
        layout.addWidget(text)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)
        dialog.resize(560, 390)
        dialog.exec()
        dialog.deleteLater()

    def download(self):
        if (not self.asset or len(self.proof) != 2 or not all(self.proof)
                or self.fetch.reply is not None or self.installing):
            return
        prompt = tr('Se comprobarán la firma del proyecto y el SHA-256 antes de instalar. El sistema puede pedir autorización. Se guardarán las preferencias y se reiniciará la interfaz.')
        if QMessageBox.question(self, tr('Actualizar ahora'), self.asset[0] + '\n\n' + prompt,
                                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                                QMessageBox.StandardButton.No) != QMessageBox.StandardButton.Yes:
            return
        self.busy(True)
        self.bar.setRange(0, 0)
        self.bar.show()
        self.message.setText(tr('Comprobando la firma del proyecto…'))
        self.fetch.start(self.tag, self.proof[0])

    def downloaded(self, data):
        file = self.fetch.asset
        if not releases.matches(data, file):
            self.install(None)
            return
        if file == self.proof[0]:
            self.manifest = data
            self.fetch.start(self.tag, self.proof[1])
            return
        if file == self.proof[1]:
            verified = releases.verify(self.manifest, data, self.tag[1:])
            if verified.get(self.asset[0]) != self.asset[1]:
                self.busy(False)
                self.bar.hide()
                self.message.setText(tr('Firma o sumas no válidas. Actualización bloqueada.'))
                return
            self.bar.setRange(0, 100)
            self.bar.setValue(0)
            self.message.setText(tr('Firma verificada. Descargando el paquete…'))
            self.fetch.start(self.tag, self.asset)
            return
        self.install(data)

    def install(self, data):
        self.busy(False)
        if data:
            self.installing = True
            self.dialog.setEnabled(False)
            self.bar.setRange(0, 0)
            self.message.setText(tr('Esperando al instalador del sistema…'))
            self.installer = Installation(self)
            self.installer.finished.connect(self.installed)
            if self.installer.start(data, self.asset, self.tag[1:]):
                return
        self.installing = False
        self.dialog.setEnabled(True)
        self.bar.hide()
        self.message.setText(tr('Descarga o verificación fallida. No se ha instalado nada.'))

    def installed(self, success):
        self.installing = False
        self.dialog.setEnabled(True)
        self.bar.hide()
        if success:
            self.restart = True
            self.dialog.accept()
        else:
            self.message.setText(tr('No se pudo confirmar la instalación. Comprueba PackageKit o instala el paquete desde GitHub.'))

    def open_release(self):
        if self.tag:
            url = QUrl(f'https://github.com/{REPO}/releases/tag/{self.tag}')
            if not QDesktopServices.openUrl(url):
                self.message.setText(tr('No se pudo abrir el navegador.'))
