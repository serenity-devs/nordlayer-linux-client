"""Native Qt widgets for the panel and interactive sign-in."""
from html import escape
from updates import Updates, VERSION
from PyQt6.QtCore import Qt, QSize
from PyQt6.QtGui import QIcon, QPixmap, QPalette
from PyQt6.QtWidgets import (QApplication,QScrollArea,QWidget,QCheckBox,QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QProxyStyle, QStyle, QListView, QStyledItemDelegate,
    QComboBox, QDialogButtonBox, QFrame, QGridLayout, QSizePolicy)
from tray import ROOT
from i18n import tr


# Compact line icons for desktops without a matching theme icon.
PATHS = {
    'configure':'M10 2h4l.6 3 2 .9 2.6-1.6 2 3.4-2.2 2v4.6l2.2 2-2 3.4-2.6-1.6-2 .9-.6 3h-4l-.6-3-2-.9-2.6 1.6-2-3.4 2.2-2V9.7l-2.2-2 2-3.4L7.4 6l2-1ZM8.5 12a3.5 3.5 0 1 0 7 0a3.5 3.5 0 1 0 -7 0',
    'user-identity':'M8 7a4 4 0 1 0 8 0a4 4 0 1 0 -8 0 M4 21v-2a6 6 0 0 1 6-6h4a6 6 0 0 1 6 6v2Z',
    'folder-network':'M3 21h18M5 21V3h10v18M15 10h5v11M8 7h1m2 0h1M8 11h1m2 0h1M9 21v-5h2v5',
    'network-wireless':'M2 8q10-9 20 0M5 12q7-7 14 0M8 16q4-4 8 0M12 20v-1',
    'network-server':'M3 4h18v6H3ZM3 14h18v6H3ZM6 7h1m-1 10h1',
    'network-wired':'M2 12a10 10 0 1 0 20 0a10 10 0 1 0 -20 0M2 12h20M12 2q-9 10 0 20q9-10 0-20',
    'security-high':'M12 2l9 4v5q0 7-9 11Q3 18 3 11V6ZM8 12l3 3 5-6',
    'help-contents':'M2 12a10 10 0 1 0 20 0a10 10 0 1 0 -20 0M9 9a3 3 0 1 1 5 2l-2 2v1M12 17v.2',
    'view-refresh':'M20 10a8 8 0 1 0 0 5M20 4v6h-6',
    'network-connect':'M12 2v10M6 6a9 9 0 1 0 12 0',
    'network-disconnect':'M12 2v10M6 6a9 9 0 1 0 12 0',
}

def symbol(name):
    icon = QIcon.fromTheme(name)
    if not icon.isNull():
        return icon
    color = QApplication.palette().text().color().name()
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="48" height="48" viewBox="0 0 24 24">
    <path d="{PATHS[name]}" fill="none" stroke="{color}" stroke-width="1.8"
    stroke-linejoin="round" stroke-linecap="round"/></svg>'''
    pix = QPixmap()
    pix.loadFromData(svg.encode(), 'SVG')
    return QIcon(pix)


def heading(text, size=12):
    label = QLabel(text)
    font = label.font()
    font.setBold(True)
    font.setPointSize(size)
    label.setFont(font)
    label.setWordWrap(True)
    return label


class Viewport(QScrollArea):
    """Fit the content normally, scroll vertically on short screens."""
    def sizeHint(self):
        hint = self.widget().sizeHint()
        hint.setHeight(min(hint.height(), max(160, self.screen().availableGeometry().height()-88)))
        return hint


def scrolling(window):
    outer = QVBoxLayout(window)
    outer.setContentsMargins(0,0,0,0)
    area = Viewport()
    area.setWidgetResizable(True)
    area.setFrameShape(QFrame.Shape.NoFrame)
    area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
    content = QWidget()
    layout = QVBoxLayout(content)
    area.setWidget(content)
    outer.addWidget(area)
    return layout


def form(dialog, scroll=False):
    layout = scrolling(dialog) if scroll else QVBoxLayout(dialog)
    layout.setContentsMargins(24,22,24,22)
    layout.setSpacing(16)
    dialog.setMinimumWidth(min(540, dialog.screen().availableGeometry().width()-48))
    return layout


def ask(parent, title, mode=QLineEdit.EchoMode.Normal, items=None, index=0):
    dlg = QDialog(parent)
    dlg.setWindowTitle(tr('Bandeja VPN para NordLayer · Inicio de sesión'))
    layout = form(dlg)
    label = heading(title)
    layout.addWidget(label)
    if items:
        field = QComboBox()
        field.addItems(items)
        field.setCurrentIndex(index)
    else:
        field = QLineEdit()
        field.setEchoMode(mode)
        field.setTextMargins(8,0,8,0)
    label.setBuddy(field)
    field.setAccessibleName(title)
    field.setMinimumHeight(42)
    font = field.font()
    font.setPointSize(max(11,font.pointSize()))
    field.setFont(font)
    layout.addWidget(field)
    buttons = QDialogButtonBox()
    cancel = buttons.addButton(tr('Cancelar'),QDialogButtonBox.ButtonRole.RejectRole)
    submit = buttons.addButton(tr('Continuar'),QDialogButtonBox.ButtonRole.AcceptRole)
    for btn in (cancel,submit):
        btn.setMinimumSize(108,34)
    submit.setDefault(True)
    if not items:
        submit.setEnabled(False)
        field.textChanged.connect(lambda text: submit.setEnabled(bool(text)))
    buttons.accepted.connect(dlg.accept)
    buttons.rejected.connect(dlg.reject)
    layout.addWidget(buttons)
    field.setFocus()
    try:
        if not dlg.exec():
            return '',False
        return (field.currentText() if items else field.text()),True
    finally:
        if not items:
            field.clear()
        dlg.deleteLater()


class Connection(QFrame):
    fields = [('account','Cuenta','user-identity'), ('org','Organización','folder-network'),
              ('network','Red actual','network-wireless'), ('gateway','Servidor','network-server'),
              ('address','Dirección IP','network-wired'), ('protocol','Protocolo','security-high')]
    def __init__(self):
        super().__init__()
        self.setObjectName('connection')
        self.setStyleSheet('#connection { background: palette(base); border-radius: 12px; }')
        grid = QGridLayout(self)
        grid.setContentsMargins(16,14,16,14)
        grid.setHorizontalSpacing(10)
        grid.setVerticalSpacing(10)
        grid.setColumnStretch(2,1)
        self.rows = {}
        for i,(key,title,icon) in enumerate(self.fields):
            glyph = QLabel()
            glyph.setPixmap(symbol(icon).pixmap(18,18))
            name = QLabel(tr(title))
            value = QLabel()
            value.setTextFormat(Qt.TextFormat.PlainText)
            value.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            value.setWordWrap(True)
            value.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Preferred)
            value.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            font = value.font()
            font.setBold(True)
            value.setFont(font)
            self.rows[key] = (glyph,name,value)
            for col,widget in enumerate(self.rows[key]):
                grid.addWidget(widget,i,col)

    def display(self,data):
        for key,(glyph,name,value) in self.rows.items():
            text = data.get(key,'')
            for widget in (glyph,name,value):
                widget.setVisible(bool(text))
            value.setText(text)
            value.setToolTip('<qt>'+escape(text)+'</qt>')
        self.setVisible(any(data.values()))


def help_dialog(parent):
    dlg = QDialog(parent)
    dlg.setWindowTitle(tr('Ayuda · Bandeja VPN para NordLayer'))
    layout = form(dlg, True)
    layout.addWidget(heading(tr('Cómo usar el icono de la bandeja'),15))
    def paragraph(text):
        label = QLabel(text)
        label.setWordWrap(True)
        layout.addWidget(label)
    if parent.tray.plasma:
        paragraph(tr('<b>Clic izquierdo o central</b> · Abre el panel para iniciar sesión, consultar la conexión o elegir otro servidor.'))
        paragraph(tr('<b>Clic derecho</b> · Conecta al último servidor elegido o desconecta la VPN sin pedir confirmación. Si falta elegir servidor, abre la lista. Si falta iniciar sesión, abre el panel.'))
        paragraph(tr('Al pasar el puntero por el escudo verás el estado actual. Si no encuentras el icono, despliega los iconos ocultos de Plasma.'))
    else:
        paragraph(tr('Si tu escritorio ofrece un icono, usa su menú para abrir el panel o cambiar la conexión. Algunos escritorios solo muestran el menú al pulsar el icono.'))
    paragraph(tr('Si no hay bandeja, cerrar la ventana la minimiza. Para salir del programa, pulsa «Salir de la app».'))
    layout.addWidget(heading(tr('Estados del escudo')))
    for key,text in [('on',tr('VPN conectada')),('off',tr('VPN desconectada')),
                     ('pending',tr('Operación en curso')),('out',tr('Sesión cerrada')),
                     ('unknown',tr('Estado desconocido. Pulsa Actualizar para comprobarlo.'))]:
        row = QHBoxLayout()
        glyph = QLabel()
        glyph.setPixmap(QIcon(f'{ROOT}/{key}.svg').pixmap(24,24))
        row.addWidget(glyph)
        label = QLabel(text)
        label.setWordWrap(True)
        row.addWidget(label,1)
        layout.addLayout(row)
    paragraph(tr('Cambiar la selección solo afecta a la próxima conexión. Ocultar el panel o salir de la aplicación mantiene el estado de la VPN.'))
    paragraph(tr('Bandeja VPN para NordLayer') + ' ' + escape(VERSION) + ' · ' + tr('Interfaz independiente y no oficial'))
    close = QDialogButtonBox()
    close.addButton(tr('Entendido'),QDialogButtonBox.ButtonRole.AcceptRole)
    close.accepted.connect(dlg.accept)
    layout.addWidget(close)
    dlg.exec()
    dlg.deleteLater()


class Preferences(QDialog):
    def showEvent(self, event):
        super().showEvent(event)
        # Some window managers restore the scroll area's minimum instead of
        # the form's size hint. Fit the full form unless the screen is shorter.
        content = self.form_layout
        content.activate()
        width = max(self.width(), self.minimumWidth())
        height = content.sizeHint().height()
        if content.hasHeightForWidth():
            height = max(height, content.totalHeightForWidth(width))
        available = max(160, self.screen().availableGeometry().height() - 88)
        self.setMinimumHeight(min(height, available))
        self.resize(width, min(available, max(height, self.height())))

    def done(self, result):
        if not self.updates.installing:
            super().done(result)

    def __init__(self, parent, settings, autostart):
        super().__init__(parent)
        self.setWindowTitle(tr('Preferencias'))
        layout = self.form_layout = form(self, True)
        layout.addWidget(heading(tr('Idioma de la aplicación')))
        self.language = QComboBox()
        self.language.setAccessibleName(tr('Idioma de la aplicación'))
        self.language.setMinimumHeight(36)
        self.language.addItem(tr('Idioma del sistema'), 'system')
        self.language.addItem('Español', 'es')
        self.language.addItem('English', 'en')
        index = self.language.findData(settings.value('language', 'system'))
        self.language.setCurrentIndex(max(0, index))
        layout.addWidget(self.language)
        self.auto = QCheckBox(tr('Abrir al iniciar el escritorio'))
        self.auto.setChecked(autostart)
        self.notify = QCheckBox(tr('Notificar cambios de conexión'))
        self.notify.setChecked(settings.value('notifications', True, type=bool))
        self.private = QCheckBox(tr('Ocultar cuenta, organización, red e IP en el panel'))
        self.private.setChecked(settings.value('privacy', False, type=bool))
        for option in (self.auto, self.notify, self.private):
            layout.addWidget(option)
        self.updates = Updates(self, settings, symbol('view-refresh'))
        layout.addWidget(self.updates)
        buttons = QDialogButtonBox()
        buttons.addButton(tr('Cancelar'), QDialogButtonBox.ButtonRole.RejectRole)
        buttons.addButton(tr('Guardar'), QDialogButtonBox.ButtonRole.AcceptRole).setDefault(True)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)


class GatewayStyle(QProxyStyle):
    """Use a scrolling list even when the desktop prefers menu-style combos."""
    def styleHint(self, hint, option=None, widget=None, returnData=None):
        if hint == QStyle.StyleHint.SH_ComboBox_Popup:
            return 0
        return super().styleHint(hint, option, widget, returnData)


class GatewayDelegate(QStyledItemDelegate):
    def sizeHint(self, option, index):
        return QSize(1, max(32, option.fontMetrics.height() + 12))

    def paint(self, painter, option, index):
        # Repaint every pixel, including disabled headers, on each hover change.
        header = not bool(index.flags() & Qt.ItemFlag.ItemIsSelectable)
        highlighted = not header and bool(option.state & QStyle.StateFlag.State_Selected)
        colors = option.palette
        group = QPalette.ColorGroup.Active
        role = QPalette.ColorRole
        bg = role.AlternateBase if header else role.Highlight if highlighted else role.Base
        fg = role.HighlightedText if highlighted else role.Text
        background = colors.color(group, bg)
        background.setAlpha(255)
        painter.save()
        painter.setClipRect(option.rect, Qt.ClipOperation.IntersectClip)
        painter.fillRect(option.rect, background)
        font = option.font
        font.setBold(header)
        painter.setFont(font)
        painter.setPen(colors.color(group, fg))
        area = option.rect.adjusted(12, 0, -10, 0)
        text = painter.fontMetrics().elidedText(index.data(), Qt.TextElideMode.ElideRight, area.width())
        painter.drawText(area, Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, text)
        painter.restore()


class GatewayBox(QComboBox):
    def __init__(self):
        super().__init__()
        # A proxy owns its base style. Never pass the shared QApplication style.
        style = GatewayStyle(QApplication.style().name())
        style.setParent(self)
        self.setStyle(style)
        view = QListView()
        view.setUniformItemSizes(True)
        view.setVerticalScrollMode(QListView.ScrollMode.ScrollPerItem)
        view.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        view.viewport().setAutoFillBackground(True)
        self.setView(view)
        self.setItemDelegate(GatewayDelegate(view))
        self.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)

    def showPopup(self):
        height = max(32, self.view().fontMetrics().height() + 12)
        available = self.screen().availableGeometry().height()
        self.setMaxVisibleItems(max(1, min(10, available // (2 * height))))
        super().showPopup()
