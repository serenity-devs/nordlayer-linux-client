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
        assert 1 < size <= 16 * 1024 * 1024 + 1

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
        reply = u.fetch.reply
        assert not u.check.isEnabled() and not u.beta.isEnabled()
        u.check.click()
        assert u.fetch.reply is reply
        reply.data = data if isinstance(data, bytes) else json.dumps(data).encode()
        reply.status = status
        reply.finished.emit()
        assert u.check.isEnabled() and not u.fetch.timeout.isActive()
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
    # A release alone cannot trigger an installation.
    import hashlib
    import installer
    from pathlib import Path
    from PyQt6.QtWidgets import QMessageBox
    from PyQt6.QtCore import QUrl
    payload = b'package'
    digest = 'sha256:' + hashlib.sha256(payload).hexdigest()
    filename = 'vpn-tray-for-nordlayer_0.10.0_all.deb'
    rpm = 'vpn-tray-for-nordlayer-0.10.0-1.noarch.rpm'
    entry = dict(release('v0.10.0'), assets=[dict(name=n, digest=digest, size=len(payload))
                                               for n in (filename, rpm)])
    for system, expected in [('fedora', rpm), ('opensuse-tumbleweed', rpm),
                             ('debian', filename), ('ubuntu', filename)]:
        with patch('installer.platform.freedesktop_os_release', return_value={'ID':system}):
            assert installer.asset_for(entry, 'v0.10.0')[0] == expected
    with patch('installer.package_format', return_value='deb'), \
            patch('updates.ROOT', Path(updates.__file__).resolve().parent), \
            patch('updates.QMessageBox.question') as confirm, patch('installer.dbus.SystemBus') as bus:
        for bad in [[], [dict(entry['assets'][0], digest=None)], entry['assets'] * 2,
                    [dict(entry['assets'][0], size=installer.MAX_PACKAGE + 1)]]:
            respond([dict(entry, assets=bad)])
            assert u.update_button.isHidden()
        respond([entry])
        assert u.update_button.isHidden() and 'bloqueada' in u.message.text()
        entry['body'] = '## Cambios\n![Imagen](https://example.invalid/x)\n---\n## Changes'
        assert updates.localized_notes(entry['body'], 'en') == 'Changes'
        assert updates.localized_notes(entry['body'], 'es') == 'Cambios'
        for name in ['SHA256SUMS', 'SHA256SUMS.asc']:
            entry['assets'].append(dict(name=name, digest=digest, size=len(payload)))
        assert 'KiB' in respond([entry]) and u.notes.isVisible()
        assert u.update_button.isVisible()
        confirm.return_value = QMessageBox.StandardButton.No
        u.update_button.click()
        assert u.fetch.reply is None
        confirm.return_value = QMessageBox.StandardButton.Yes
        u.update_button.click()
        assert get.call_args.args[0].url().toString().endswith('/v0.10.0/SHA256SUMS')
        reply = u.fetch.reply
        reply.attribute = lambda key: (302 if key == QNetworkRequest.Attribute.HttpStatusCodeAttribute
                                       else QUrl('https://release-assets.githubusercontent.com.invalid/fake'))
        reply.finished.emit()
        assert u.fetch.reply is None and not u.installing

        def send(data):
            u.fetch.reply.data = data
            u.fetch.reply.finished.emit()

        def download():
            u.update_button.click()
            send(payload)
            assert get.call_args.args[0].url().toString().endswith('/SHA256SUMS.asc')
            send(payload)

        download()
        assert 'bloqueada' in u.message.text() and not u.fetch.reply
        with patch('updates.releases.verify', return_value={filename:digest[7:]}):
            download()
            assert get.call_args.args[0].url().toString().endswith('/' + filename)
            send(b'changed')
            assert 'verificación fallida' in u.message.text()
            with patch('installer.valid_package', return_value=False):
                download()
                send(payload)
            bus.assert_not_called()
            with patch('installer.valid_package', return_value=True):
                bus.side_effect = installer.dbus.DBusException('unavailable')
                download()
                send(payload)
                assert 'PackageKit' in u.message.text() and not u.installing and dialog.isEnabled()
                assert not Path(u.installer.path).exists()
    notices = []
    daily = updates.DailyCheck(dialog, settings, notices.append)
    daily.check()
    assert daily.fetch.reply is None and not u.daily.isChecked()
    settings.setValue('dailyUpdates', True)
    daily.check()
    daily.fetch.reply.data = b"{"
    daily.fetch.reply.finished.emit()
    assert not settings.contains("lastCheck") and settings.contains("lastAttempt")
    daily.check()
    assert daily.fetch.reply is None
    settings.setValue("lastAttempt", 0)
    for count in (1, 2):
        settings.setValue('lastCheck', 0)
        daily.check()
        daily.fetch.reply.data = json.dumps([entry]).encode()
        daily.fetch.reply.finished.emit()
        daily.check()
        assert daily.fetch.reply is None and len(notices) == 1
    assert 'v0.10.0' in notices[0]
    settings.setValue('dailyUpdates', False)
    u.check.click()
    u.fetch.timeout.timeout.emit()
    assert u.fetch.reply is None and 'No se pudo' in u.message.text()
    u.check.click()
    u.fetch.reply.data = b'x' * (updates.LIMIT + 1)
    u.fetch.reply.readyRead.emit()
    assert u.fetch.reply is None and u.check.isEnabled()
    u.check.click()
    dialog.reject()
    assert u.fetch.reply is None
    settings.setValue('includeBeta', True)
    set_language('en')
    dialog = Preferences(None, settings, False)
    dialog.resize(540, 85)
    dialog.show()
    app.processEvents()
    available = dialog.screen().availableGeometry().height() - 88
    assert dialog.height() >= min(available, dialog.form_layout.sizeHint().height())
    assert dialog.minimumHeight() >= min(available, dialog.form_layout.sizeHint().height())
    assert dialog.updates.beta.isChecked()
    assert dialog.updates.check.text() == 'Check for updates'
print('Consulta manual, versiones, betas, enlace, errores y cancelación correctos')
