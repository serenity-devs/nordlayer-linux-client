"""Generate bilingual captures from simulated data. No VPN or session bus required."""
import os
import tempfile
from pathlib import Path
from unittest.mock import patch

os.environ['QT_QPA_PLATFORM'] = 'offscreen'
from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QIcon
import main
import widgets


class PreviewTray:
    available = True
    plasma = True

    def __init__(self, *args):
        pass

    def animate(self, frame):
        from tray import working_icon
        return working_icon(frame)

    def update(self, key, title):
        return QIcon(str(Path(__file__).parent / (key + '.svg')))


def save(widget, name):
    app.processEvents()
    if not widget.grab().save(str(output / name)):
        raise OSError(name)


if __name__ == '__main__':
    output = Path(__file__).parent / 'docs' / 'screenshots'
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as config:
        os.environ['XDG_CONFIG_HOME'] = config
        app = QApplication([])
        app.setStyle('Fusion')
        with patch.object(main, 'is_plasma', return_value=True), patch.object(main, 'Tray', PreviewTray), \
                patch.object(main.Panel, 'refresh'):
            panel = main.Panel(None)
            panel.timer.stop()
            panel.settings.setValue('notifications', False)
            panel.settings.setValue('server', 'example')
            panel.show()
            for lang in ('es', 'en'):
                main.set_language(lang)
                panel.retranslate()
                office = 'Oficina' if lang == 'es' else 'Office'
                data = dict(account='alex@example.org', org='Example', network='Studio',
                            gateway=office, address='192.0.2.42', protocol='NordLynx')
                panel.receive(('on', {'example': (office, 'private')}, data))
                save(panel, f'connected-{lang}.png')
                dialog = widgets.Preferences(panel, panel.settings, False)
                dialog.language.setCurrentIndex(dialog.language.findData(lang))
                dialog.show()
                save(dialog, f'preferences-{lang}.png')
                dialog.close()
                panel.receive(('off', None, {}))
                panel.render(main.tr('Conectando con {server}…').format(server=office))
                panel.animate()
                save(panel, f'activity-{lang}.png')
                panel.render()
