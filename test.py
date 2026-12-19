import os, tempfile, time, threading
from pathlib import Path
assert os.environ.get('QT_QPA_PLATFORM')=='offscreen'
import main, backend, dbus
from dbus.mainloop.pyqt6 import DBusQtMainLoop
from PyQt6.QtWidgets import QApplication, QPushButton
from PyQt6.QtTest import QTest
from PyQt6.QtCore import Qt
from tray import APP,SNI,PROPS
DBusQtMainLoop(set_as_default=True)
tmp=tempfile.TemporaryDirectory()
os.environ['XDG_CONFIG_HOME']=tmp.name
app=QApplication([])
main.QIcon.setThemeName('breeze')
main.QSettings('Local','VPNTrayForNordLayer').setValue('language','es')
bus=dbus.SessionBus()
assert not bus.name_has_owner('org.kde.plasmashell')
bus.request_name(APP)
bus.request_name('org.kde.plasmashell')
for msg,expected in [('VPN: Connected','on'),('VPN status: Disconnected\nNetwork: Connected','off'),('Not logged in','out'),('Network: Connected','unknown'),('VPN: Connecting','pending'),('','unknown')]:
    assert backend.state(0,msg)==expected
rows='Private gateways:\nName/Country │ ID\nHQ           │ office-hq\n'
assert backend.gateways(rows)=={'office-hq':('HQ','private')}
assert not backend.gateways('Test │ --help')
script=Path(tmp.name)/'mock'
script.write_text("""#!/usr/bin/python3
print('1: Email and password')
print('2: Google')
assert input('Select [number]: ')=='1'
assert input('Email * ')=='me@example.invalid'
assert input('Password * ')=='test'
assert input('Verification code: ')=='000000'
""")
script.chmod(0o700)
assert backend.login('org', lambda i,c,u:['1','me@example.invalid','test','000000'][i],threading.Event(),str(script))
script.write_text("""#!/usr/bin/python3
import sys
print('Available login methods:')
print('1: Email and password')
assert input('Select [number]: ')=='1'
assert input('Email: ')=='me@example.invalid'
print('Available 2FA methods:')
print('1: Authenticator app')
print('2: Recovery code')
assert input('Select [number]: ')=='1'
print('Press CTRL-c to go back to the last step.')
assert input('Enter code from your authenticator: ')=='000000'
print('Logged in.')
if sys.argv[-1]=='optional':
    print('How would you like to set authentication for future logins?')
    print('1: Enable authentication with SMS')
    print('2: Skip for now')
    assert input('Select [number]: ')=='2'
""")
def respond(i,choices,url):
    seen.append(i)
    if i==0:
        _,idx=backend.choice_dialog(choices)
        return choices[idx][0]
    return {1:'me@example.invalid',3:'000000'}[i]
for org in ('optional','normal'):
    seen=[]
    assert backend.login(org,respond,threading.Event(),str(script))
    assert seen==[0,1,0,3]+([0] if org=='optional' else [])
assert backend.choice_dialog([('1','Skip for now'),('2','Enable authentication with SMS')])[1]==0
rows='Private gateways:\nName/Country │ ID │\nHQ   │ o\u200bf\u200bfice-hq │\nShared gateways:\nSpain │ e\u200bs │\n'
assert backend.gateways(rows)=={'office-hq':('HQ','private'),'es':('Spain','shared')}
assert backend.select_gateway(backend.gateways(rows),'es')=='es'
assert not backend.select_gateway(backend.gateways('Shared gateways:\nSpain │ es │'),'')
print('Login con contraseña, 2FA con y sin SMS, tablas y selección correctos')
calls=[]
online=False
def fake(*args):
    global online
    calls.append(args)
    if args[0]=='status':
        return 0,'Login: Logged in [alex.martinez@example.org Ejemplo]\nVPN: '+('Connected\nCurrent network: Oficina 5G\nGateway: HQ\nServer address: 192.0.2.42\nProtocol: NordLynx' if online else 'Not Connected\nCurrent network: Test')
    if args[0]=='gateways':
        return 0,rows
    if args[0]=='connect':
        assert args[1] in ('office-hq','es')
        online=True
    if args[0]=='disconnect':
        online=False
    return 0,''
backend.CLI=str(script)
backend.run=fake
legacy=main.QSettings('Local','NordLayerTray')
legacy.setValue('server','office-hq')
legacy.setValue('privacy',True)
legacy.sync()
panel=main.Panel(bus)
assert not panel.settings.contains('server') and not panel.settings.contains('privacy')
assert Path(panel.path).name=='vpn-tray-for-nordlayer.desktop'
assert APP=='io.github.serenity_devs.nordlayer_linux_client'

def wait(cond):
    end=time.monotonic()+3
    while not cond():
        app.processEvents()
        time.sleep(.005)
        assert time.monotonic()<end
wait(lambda:panel.job is None)
assert panel.key=='off' and not panel.servers.currentData() and not panel.power.isEnabled()
assert not backend.select_gateway({'a':('Only','private')},'')
assert not backend.select_gateway({'a':('Only','')},'')
assert main.change('connect','') and not online
box = panel.servers
assert box.itemText(0)=='Privados (1)' and box.itemText(2)=='Compartidos (1)'
assert not box.model().item(0).isEnabled() and not box.model().item(2).isSelectable()
def choose(key):
    idx=box.findData(key)
    assert idx>=0
    box.setCurrentIndex(idx)
    box.activated.emit(idx)
    assert main.QSettings('Local','VPNTrayForNordLayer').value('server')==key
panel.hide()
def invoke(name,*args,interface=SNI):
    result=[]
    getattr(bus.get_object(APP,'/StatusNotifierItem',introspect=False),name)(
        *args,dbus_interface=interface,reply_handler=lambda *a:result.append(a),
        error_handler=lambda err:result.append(err))
    wait(lambda:result and panel.job is None)
    assert isinstance(result[0],tuple),result
    return result[0]
props=invoke('GetAll',SNI,interface=PROPS)[0]
assert props['IconPixmap'][0][0]>0
saved_availability = panel.tray.available
panel.tray.available = True
panel.render(main.tr('Desconectando la VPN…'))
panel.animate()
first = panel.tray.props['IconPixmap']
panel.animate()
assert first != panel.tray.props['IconPixmap']
panel.tray.available = saved_availability
panel.render()
assert not panel.animation.isActive()
invoke('ContextMenu',0,0)
assert panel.isVisible() and box.view().isVisible() and not online
box.hidePopup()
assert not panel.prefs.icon().isNull()
panel.timer.stop()
panel.populate_servers({'office-hq':('HQ','private'), **{
    str(i): (f'Location {i:02d}', 'shared') for i in range(46)}})
box.showPopup()
QTest.qWait(120)
view = box.view()
popup = view.window()
assert popup.height() <= box.screen().availableGeometry().height()//2 + 12
assert view.verticalScrollBar().maximum()>0
def center(row):
    return view.visualRect(box.model().index(row,0)).center()
for row in [1,2,3,2,4,2]:
    QTest.mouseMove(view.viewport(),center(row))
    QTest.qWait(25)
assert box.currentIndex()==-1
assert not view.model().index(2,0).flags() & Qt.ItemFlag.ItemIsSelectable
if os.getenv('PREVIEW'):
    popup.grab().save(str(Path(os.environ['PREVIEW']).with_name('gateways.png')))
view.scrollToBottom()
QTest.qWait(100)
point=center(box.count()-1)
assert view.viewport().rect().contains(point)
QTest.mouseClick(view.viewport(),Qt.MouseButton.LeftButton,pos=point)
wait(lambda:not view.isVisible())
assert box.currentData()=='45'
panel.populate_servers(backend.gateways(rows))
choose('office-hq')
assert panel.power.isEnabled()
panel.hide()
invoke('Activate',0,0)
assert panel.isVisible() and not online
app.processEvents()
if os.getenv('PREVIEW'):
    panel.grab().save(os.environ['PREVIEW'])
invoke('ContextMenu',0,0)
assert online and panel.key=='on' and panel.details.get('gateway')=='HQ'
assert ('connect','office-hq') in calls
expected = dict(account='alex.martinez@example.org',org='Ejemplo',network='Oficina 5G',
                gateway='HQ',address='192.0.2.42',protocol='NordLynx')
assert panel.details==expected
assert all(panel.connection.rows[k][2].text()==v for k,v in expected.items())
assert main.backend.details('Current network: Test:Guest')=={'network':'Test:Guest'}
def snapshot(widget,name):
    if os.getenv('PREVIEW'):
        widget.grab().save(str(Path(os.environ['PREVIEW']).with_name(name+'.png')))
app.processEvents()
snapshot(panel,'conectado')
def check_dialog(name):
    dlg=app.activeModalWidget()
    field=dlg.findChild(main.QLineEdit)
    if field:
        field.setText('alejandra.martinez@example.org')
        assert field.width()>=440 and field.height()>=42
    assert dlg.width()>=500
    snapshot(dlg,name)
    dlg.accept()
main.QTimer.singleShot(60,lambda:check_dialog('ayuda'))
panel.help.click()
main.QTimer.singleShot(60,lambda:check_dialog('correo'))
assert main.ask(panel,'Correo electrónico')==('alejandra.martinez@example.org',True)
main.QTimer.singleShot(60,lambda:check_dialog('opciones'))
assert main.ask(panel,'Elige un método',items=['Aplicación','Código'],index=1)==('Código',True)
print('Panel conectado, diálogos y ayuda correctos')
def prefs(lang, private, notifications, start, save=True):
    def edit():
        dlg=app.activeModalWidget()
        assert isinstance(dlg,main.Preferences)
        dlg.language.setCurrentIndex(dlg.language.findData(lang))
        dlg.private.setChecked(private)
        dlg.notify.setChecked(notifications)
        dlg.auto.setChecked(start)
        dlg.updates.beta.setChecked(True)
        snapshot(dlg,'preferences-'+main.tr('Ayuda'))
        if save:
            dlg.accept()
        else:
            dlg.reject()
    main.QTimer.singleShot(40,edit)
    panel.prefs.click()

notices=[]
panel.tray.notify=notices.append
prefs('en',True,False,True,False)
assert not panel.settings.contains('includeBeta')
assert panel.prefs.text()=='Preferencias' and not Path(panel.path).exists()
prefs('en',True,False,True)
assert panel.settings.value('includeBeta', type=bool)
assert panel.title.text()=='VPN connected' and panel.power.text()=='Disconnect'
assert panel.prefs.text()=='Preferences' and box.currentData()=='office-hq'
assert box.itemText(0)=='Private gateways (1)' and Path(panel.path).exists()
assert main.QSettings('Local','VPNTrayForNordLayer').value('language')=='en'
assert 'Exec=/usr/bin/vpn-tray-for-nordlayer --hidden' in Path(panel.path).read_text()
for k in ('account','org','network','address'):
    field=panel.connection.rows[k][2]
    assert field.isHidden() and not field.text() and expected[k] not in field.toolTip()
assert panel.connection.rows['gateway'][1].text()=='Gateway'
assert panel.tray.props['ToolTip'][3]=='VPN connected · HQ · NordLynx'
app.processEvents()
snapshot(panel,'private-en')
main.QTimer.singleShot(50,lambda:check_dialog('help-en'))
panel.help.click()
count=len(calls)
choose('es')
assert online and len(calls)==count and panel.details.get('gateway')=='HQ'
invoke('ContextMenu',0,0)
assert not online and panel.key=='off' and not panel.connection.isVisible()

assert box.currentData()=='es'
panel.receive(('out',None,{}))
panel.receive(main.inspect(True))
assert box.currentData()=='es'
invoke('ContextMenu',0,0)
assert online and ('connect','es') in calls
invoke('ContextMenu',0,0)
rows=rows.split('Shared gateways:')[0]
panel.receive(main.inspect(True))
assert not box.currentData() and not panel.power.isEnabled()
assert main.change('connect','es') and not online
choose('office-hq')
panel.receive(main.inspect(True))
assert box.currentData()=='office-hq'
assert not notices
prefs('es',False,True,False)
assert not Path(panel.path).exists() and panel.prefs.text()=='Preferencias'
assert box.currentData()=='office-hq' and panel.power.text()=='Conectar'
panel.receive(('on',None,expected))
assert notices==['VPN conectada'] and panel.connection.rows['account'][2].text()==expected['account']
print('Preferencias, idioma, privacidad y notificaciones correctos')
rows+='Private gateways:\nAnother │ two\n'
assert main.change('connect','') and not online
assert main.change('connect','missing') and not online
assert not main.change('connect','office-hq') and online
assert main.change('connect','office-hq') and online
print('Bandeja, panel, conmutación, inicio automático y selección correctos')

# Cancellation must restore the signed-out panel without duplicate controls.
backend.run=lambda *args: (0,'Login: Logged out')
original_login = backend.login
backend.login=lambda org,ask,stop: bool(ask(1,[],''))
panel.receive(main.inspect(True))
panel.open_panel()
QTest.qWait(100)
def visible_buttons():
    return [(btn.text(),btn.geometry().getRect()) for btn in panel.findChildren(QPushButton)
            if btn.isVisible() and btn.window()==panel]
before=visible_buttons()
def enter_org():
    dialog=app.activeModalWidget()
    dialog.findChild(main.QLineEdit).setText('demo')
    dialog.accept()
def reject_email():
    assert panel.cancel.isVisible() and not panel.console.isVisible()
    app.activeModalWidget().reject()
for _ in range(3):
    main.QTimer.singleShot(40,enter_org)
    panel.account.click()
    main.QTimer.singleShot(100,reject_email)
    wait(lambda:panel.job is None)
    QTest.qWait(80)
    assert visible_buttons()==before and not panel.busy and panel.key=='out'
    assert panel.console.isVisible() and not panel.cancel.isVisible()
print('Lista larga, selección final y cancelaciones correctas con',app.style().name())

backend.login = original_login
# The host client must never run during these checks.
script.chmod(0o600)
panel.receive(main.inspect(True))
assert panel.key=='blocked' and panel.install.isVisible()
script.unlink()
panel.receive(main.inspect(True))
assert panel.key=='missing' and panel.install.isVisible()
assert panel.account.isHidden() and panel.console.isHidden() and panel.power.isHidden()
snapshot(panel,'missing')
script.write_text('#!/bin/sh\nexit 1\n')
script.chmod(0o700)
panel.receive(main.inspect(True))
assert panel.key=='out' and panel.account.isVisible() and panel.install.isHidden()
from unittest.mock import patch
with patch('backend.os.access',side_effect=lambda path,flag: path=='/usr/bin/gnome-terminal'):
    assert backend.terminal_command()==('/usr/bin/gnome-terminal',['--',backend.CLI,'login'])
with patch('backend.os.access',return_value=False):
    assert backend.terminal_command() is None
print('Detección, recuperación y selección de terminal correctas')

# Simulate the Plasma panel restarting on the private session bus.
from tray import WATCH
class Watcher(dbus.service.Object):
    @dbus.service.method(WATCH, in_signature='s')
    def RegisterStatusNotifierItem(self, name):
        assert name==APP

watcher=Watcher(bus,'/StatusNotifierWatcher')
for _ in range(2):
    bus.request_name(WATCH)
    wait(lambda:panel.tray.available)
    assert panel.hide_button.text()=='Ocultar'
    panel.close()
    assert not panel.isVisible()
    bus.release_name(WATCH)
    wait(lambda:panel.isVisible() and not panel.tray.available)
    assert panel.hide_button.text()=='Minimizar'
print('Registro y recuperación de la bandeja de Plasma correctos')

# No browser, real credentials or client are required for these checks.
with patch.object(main.QDesktopServices,'openUrl',return_value=True) as opened:
    for bad in ['http://auth.nordlayer.com/x','https://auth.nordlayer.com.example.org/x',
                'https://other@auth.nordlayer.com/x','https://auth.nordlayer.com:8443/x','file:///tmp/x']:
        assert not main.open_sso(bad)
    opened.assert_not_called()
    assert main.open_sso('https://auth.nordlayer.com/v1/example')
    opened.assert_called_once()
with patch('backend.pexpect.spawn') as spawn:
    for bad in ['--help','invalid\nvalue','']:
        assert not backend.login(bad,None,threading.Event())
    spawn.assert_not_called()
with patch.object(main,'inspect',return_value=('on',{},{})), patch.object(backend,'run') as command:
    assert main.change('connect','demo')
    command.assert_not_called()
with patch.object(main,'inspect',return_value=('off',{},{})), patch.object(backend,'run') as command:
    assert main.change('disconnect','demo')
    command.assert_not_called()
print('Validación del acceso y cambios de estado correctos')

# A successful update saves settings and replaces the UI, never the VPN client.
def confirm_restart():
    dialog = app.activeModalWidget()
    dialog.updates.installing = True
    dialog.reject()
    assert dialog.isVisible()
    dialog.updates.installed(True)

with patch('main.os.execl') as restart, patch.object(backend,'run') as command:
    main.QTimer.singleShot(60, confirm_restart)
    panel.preferences()
    restart.assert_called_once_with(main.LAUNCHER, main.LAUNCHER)
    command.assert_not_called()
