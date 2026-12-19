"""Exercise release checks without talking to GitHub or starting a browser."""
import json
import tempfile
from unittest.mock import patch

from PyQt6.QtCore import QObject, QSettings, pyqtSignal
from PyQt6.QtNetwork import QNetworkReply, QNetworkRequest
from PyQt6.QtWidgets import QApplication
import updates
from widgets import Preferences
from i18n import set_language


def release(tag, beta=False, draft=False):
    return dict(tag_name=tag, prerelease=beta, draft=draft, html_url='https://example.invalid')


class Reply(QObject):
    readyRead = pyqtSignal()
    finished = pyqtSignal()
    status = 200
    data = b'[]'
    cancelled = False

    def attribute(self, key):
        return self.status

    def error(self):
        return (QNetworkReply.NetworkError.OperationCanceledError if self.cancelled
                else QNetworkReply.NetworkError.NoError)

    def setReadBufferSize(self, size):
        assert size == updates.LIMIT + 1

    def bytesAvailable(self):
        return len(self.data)

    def readAll(self):
        return self.data

    def abort(self):
        self.cancelled = True
        self.finished.emit()


app = QApplication([])
with tempfile.TemporaryDirectory() as tmp, patch('updates.VERSION', '0.9.0'), \
        patch('updates.QNetworkAccessManager.get', side_effect=lambda req: Reply()) as get, \
        patch('updates.QDesktopServices.openUrl', return_value=True) as browser:
    settings = QSettings(tmp + '/settings.ini', QSettings.Format.IniFormat)
    dialog = Preferences(None, settings, False)
    dialog.show()
    u = dialog.updates
    get.assert_not_called()
    assert not u.beta.isChecked()

    def respond(data, status=200):
        u.check.click()
        reply = u.reply
        assert not u.check.isEnabled() and not u.beta.isEnabled()
        u.check.click()
        assert u.reply is reply
        reply.data = data if isinstance(data, bytes) else json.dumps(data).encode()
        reply.status = status
        reply.finished.emit()
        assert u.check.isEnabled() and not u.timeout.isActive()
        return u.message.text()

    assert 'estables' in respond([])
    req = get.call_args.args[0]
    assert req.url().toString() == updates.API
    assert req.attribute(QNetworkRequest.Attribute.RedirectPolicyAttribute) == QNetworkRequest.RedirectPolicy.ManualRedirectPolicy
    releases = [release('v0.9.0'), release('v0.10.0'), release('v1.0.0', True),
                release('v2.0.0', draft=True), release('v3.0.0/../../other')]
    assert 'v0.10.0' in respond(releases)
    assert u.open.isVisible()
    browser.assert_not_called()
    u.open.click()
    assert browser.call_args.args[0].toString() == 'https://github.com/serenity-devs/nordlayer-linux-client/releases/tag/v0.10.0'
    u.beta.click()
    assert u.open.isHidden()
    assert 'v1.0.0 (beta)' in respond(releases)
    assert 'No hay una versión' in respond([release('v0.9.0'), release('v0.8.9')])
    assert u.open.isHidden()
    for data, code in [(b'{', 200), ({}, 200), ([], 302), ([], 500)]:
        assert 'No se pudo' in respond(data, code)
    assert 'limitado' in respond([], 429)
    u.check.click()
    u.timeout.timeout.emit()
    assert u.reply is None and 'No se pudo' in u.message.text()
    u.check.click()
    u.reply.data = b'x' * (updates.LIMIT + 1)
    u.reply.readyRead.emit()
    assert u.reply is None and u.check.isEnabled()
    u.check.click()
    dialog.reject()
    assert u.reply is None
    settings.setValue('includeBeta', True)
    set_language('en')
    dialog = Preferences(None, settings, False)
    assert dialog.updates.beta.isChecked()
    assert dialog.updates.check.text() == 'Check for updates'
print('Consulta manual, versiones, betas, enlace, errores y cancelación correctos')
