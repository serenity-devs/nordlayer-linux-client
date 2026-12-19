"""On-demand release checks for the tray application, independent of the VPN."""
import json
import re
from pathlib import Path

from PyQt6.QtCore import QTimer, QUrl, Qt
from PyQt6.QtGui import QDesktopServices
from PyQt6.QtNetwork import QNetworkAccessManager, QNetworkRequest, QNetworkReply
from PyQt6.QtWidgets import QCheckBox, QFrame, QHBoxLayout, QLabel, QPushButton, QVBoxLayout

from i18n import tr

VERSION = Path(__file__).with_name('VERSION').read_text(encoding='ascii').strip()
REPO = 'serenity-devs/nordlayer-linux-client'
API = f'https://api.github.com/repos/{REPO}/releases?per_page=100'
LIMIT = 2 * 1024 * 1024


def latest(data, include_beta):
    releases = json.loads(data)
    if not isinstance(releases, list):
        raise ValueError
    candidates = []
    for item in releases:
        if not isinstance(item, dict) or type(item.get('prerelease')) is not bool:
            raise ValueError
        if item.get('draft') is not False or (item['prerelease'] and not include_beta):
            continue
        tag = item.get('tag_name')
        if isinstance(tag, str) and re.fullmatch(r'v[0-9]{1,9}\.[0-9]{1,9}\.[0-9]{1,9}', tag):
            candidates.append((tuple(map(int, tag[1:].split('.'))), tag, item['prerelease']))
    return max(candidates, default=None)


class Updates(QFrame):
    def __init__(self, parent, settings, icon):
        super().__init__(parent)
        self.network = QNetworkAccessManager(self)
        self.reply = None
        self.timeout = QTimer(self)
        self.timeout.setSingleShot(True)
        self.timeout.timeout.connect(self.abort)
        parent.finished.connect(self.abort)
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
        self.message = QLabel()
        self.message.setTextFormat(Qt.TextFormat.PlainText)
        self.message.setWordWrap(True)
        layout.addWidget(self.message)
        self.open = QPushButton(tr('Ver versión en GitHub'))
        self.open.setAutoDefault(False)
        self.open.clicked.connect(self.open_release)
        layout.addWidget(self.open)
        self.beta.toggled.connect(self.reset)
        self.reset()

    def reset(self):
        self.tag = None
        self.open.hide()
        self.message.setText(tr('Consulta GitHub solo al pulsar el botón.'))

    def start(self):
        if self.reply is not None:
            return
        self.reset()
        self.check.setEnabled(False)
        self.beta.setEnabled(False)
        self.message.setText(tr('Buscando actualizaciones…'))
        request = QNetworkRequest(QUrl(API))
        request.setRawHeader(b'User-Agent', b'VPN-Tray-for-NordLayer')
        request.setRawHeader(b'Accept', b'application/vnd.github+json')
        request.setAttribute(QNetworkRequest.Attribute.RedirectPolicyAttribute,
                             QNetworkRequest.RedirectPolicy.ManualRedirectPolicy)
        self.reply = self.network.get(request)
        self.reply.setReadBufferSize(LIMIT + 1)
        self.reply.readyRead.connect(self.check_size)
        self.reply.finished.connect(self.finish)
        self.timeout.start(12000)

    def check_size(self):
        if self.reply is not None and self.reply.bytesAvailable() > LIMIT:
            self.abort()

    def abort(self):
        if self.reply is not None:
            self.reply.abort()

    def finish(self):
        self.timeout.stop()
        reply, self.reply = self.reply, None
        self.check.setEnabled(True)
        self.beta.setEnabled(True)
        reply.deleteLater()
        status = reply.attribute(QNetworkRequest.Attribute.HttpStatusCodeAttribute)
        if status in (403, 429):
            self.message.setText(tr('GitHub ha limitado las consultas. Inténtalo más tarde.'))
            return
        try:
            if (status != 200 or reply.error() != QNetworkReply.NetworkError.NoError
                    or reply.bytesAvailable() > LIMIT):
                raise ValueError
            result = latest(bytes(reply.readAll()), self.beta.isChecked())
        except (ValueError, RecursionError):
            self.message.setText(tr('No se pudo consultar GitHub. Vuelve a intentarlo.'))
            return
        if result is None:
            text = tr('No hay versiones publicadas.') if self.beta.isChecked() else tr('Aún no hay versiones estables publicadas.')
        elif result[0] <= tuple(map(int, VERSION.split('.'))):
            text = tr('No hay una versión más reciente.')
        else:
            _, self.tag, beta = result
            text = tr('Nueva versión disponible') + ' · ' + self.tag + (' (beta)' if beta else '')
            self.open.show()
        self.message.setText(text)

    def open_release(self):
        if self.tag:
            url = QUrl(f'https://github.com/{REPO}/releases/tag/{self.tag}')
            if not QDesktopServices.openUrl(url):
                self.message.setText(tr('No se pudo abrir el navegador.'))
