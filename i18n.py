"""Spanish source strings, English fallback for other desktop languages."""
from PyQt6.QtCore import QLocale

_language = 'es'


def resolve_language(choice):
    if choice in ('en', 'es'):
        return choice
    for tag in QLocale.system().uiLanguages():
        language = tag.split('-')[0].lower()
        if language in ('es', 'en'):
            return language
    return 'en'


def set_language(choice):
    global _language
    _language = resolve_language(choice)


def language_code():
    return _language


def tr(text):
    return EN.get(text, text) if _language == 'en' else text


EN = {
    'Bandeja VPN para NordLayer': 'VPN Tray for NordLayer',
    'Interfaz independiente y no oficial': 'Independent, unofficial interface',
    'Falta NordLayer': 'NordLayer not installed',
    'Cliente sin permisos': 'Permission denied',
    'Instala el cliente oficial de NordLayer y pulsa Actualizar.': 'Install the official NordLayer client, then click Refresh.',
    'No se puede ejecutar /usr/bin/nordlayer. Revisa los permisos del cliente.': 'Cannot run /usr/bin/nordlayer. Check the client permissions.',
    'Minimizar': 'Minimize',
    'Abrir el panel': 'Open panel',
    'Guía oficial de instalación': 'Official installation guide',
    'Si tu escritorio ofrece un icono, usa su menú para abrir el panel o cambiar la conexión. Algunos escritorios solo muestran el menú al pulsar el icono.': 'If your desktop shows a tray icon, use its menu to open the panel or change the connection. Some desktops only show a menu when you click the icon.',
    'Si no hay bandeja, cerrar la ventana la minimiza. Para salir del programa, pulsa «Salir de la app».': 'Without a tray, closing the window minimizes it. To exit, click “Quit app”.',

    'Sin sesión': 'Signed out',
    'Estado desconocido': 'Unknown status',
    'En proceso': 'Working…',
    'VPN conectada': 'VPN connected',
    'VPN desconectada': 'VPN disconnected',
    'Selecciona un servidor disponible antes de conectar.': 'Select an available gateway before connecting.',
    'El estado ha cambiado o no está disponible. Revisa la conexión.': 'The connection status changed or is unavailable. Check your connection.',
    'NordLayer no pudo completar la operación. Revisa las políticas de tu empresa.': 'NordLayer could not complete the operation. Check your organization’s policies.',
    'Ayuda': 'Help',
    'Cómo usar el icono de la bandeja (F1)': 'How to use the tray icon (F1)',
    'Servidor para la próxima conexión': 'Gateway for the next connection',
    'Selecciona un servidor…': 'Select a gateway…',
    'Conectar': 'Connect',
    'Desconectar': 'Disconnect',
    'Iniciar sesión': 'Sign in',
    'Cerrar sesión': 'Sign out',
    'Actualizar': 'Refresh',
    'Iniciar sesión en la terminal': 'Sign in using the terminal',
    'Cancelar inicio de sesión': 'Cancel sign-in',
    'Abrir al iniciar el escritorio': 'Launch when signing in to the desktop',
    'Ocultar': 'Hide',
    'Salir de la app': 'Quit app',
    'Consultando NordLayer…': 'Checking NordLayer…',
    'Inicio automático': 'Autostart',
    'No se pudo actualizar el inicio automático.': 'Could not change the autostart setting.',
    'Comprueba nordlayer status en la terminal. No se cambiará la VPN sin conocer su estado.': 'Run nordlayer status in the terminal. VPN controls are disabled until the status is known.',
    'Accede con tu cuenta de empresa.': 'Sign in with your work account.',
    'Esperando a NordLayer…': 'Waiting for NordLayer…',
    'No se han podido leer los servidores.': 'Could not load gateways.',
    'El servidor guardado ya no está disponible. Elige otro.': 'The saved gateway is unavailable. Choose another.',
    'Elige un servidor. Se recordará para próximas conexiones.': 'Choose a gateway. Your choice will be saved for future connections.',
    'Privados': 'Private gateways',
    'Privado': 'Private',
    'Compartidos': 'Shared gateways',
    'Compartido': 'Shared',
    'Otros servidores': 'Other gateways',
    'Otro': 'Other',
    'No se pudo completar la operación.': 'Could not complete the operation.',
    'Consulta en curso. Vuelve a intentarlo en unos segundos.': 'Checking status. Try again in a few seconds.',
    'Actualizando conexión…': 'Updating connection…',
    'Ejecuta nordlayer login en tu terminal.': 'Run nordlayer login in your terminal.',
    '¿Cerrar tu sesión de NordLayer? Se puede interrumpir la VPN.': 'Sign out of NordLayer? This may interrupt the VPN connection.',
    'No se pudo cerrar la sesión.': 'Could not sign out.',
    'Cerrando sesión…': 'Signing out…',
    'Identificador de la organización': 'Organization ID',
    'No se completó el acceso. Prueba el inicio de sesión en la terminal.': 'Sign-in did not finish. Try signing in using the terminal.',
    'Iniciando sesión…': 'Signing in…',
    'Correo y contraseña': 'Email and password',
    'Aplicación de autenticación': 'Authenticator app',
    'Código de recuperación': 'Recovery code',
    'Activar autenticación por SMS': 'Enable authentication with SMS',
    'Omitir por ahora': 'Skip for now',
    'Correo electrónico': 'Email address',
    'Contraseña': 'Password',
    'Código de verificación': 'Verification code',
    '¿Configurar otro método para futuros accesos?': 'Set up another method for future sign-ins?',
    'Selecciona el segundo factor': 'Select a second factor',
    'Selecciona un método de acceso': 'Select a sign-in method',
    'Bandeja VPN para NordLayer · Inicio de sesión': 'VPN Tray for NordLayer · Sign in',
    'Cancelar': 'Cancel',
    'Continuar': 'Continue',
    'Cuenta': 'Account',
    'Organización': 'Organization',
    'Red actual': 'Current network',
    'Servidor': 'Gateway',
    'Dirección IP': 'IP address',
    'Protocolo': 'Protocol',
    'Ayuda · Bandeja VPN para NordLayer': 'Help · VPN Tray for NordLayer',
    'Cómo usar el icono de la bandeja': 'Using the system tray icon',
    '<b>Clic izquierdo o central</b> · Abre el panel para iniciar sesión, consultar la conexión o elegir otro servidor.': '<b>Left or middle click</b> · Open the panel to sign in, check your connection or choose another gateway.',
    '<b>Clic derecho</b> · Conecta al último servidor elegido o desconecta la VPN sin pedir confirmación. Si falta elegir servidor, abre la lista. Si falta iniciar sesión, abre el panel.': '<b>Right click</b> · Connect to the last selected gateway or disconnect without confirmation. If you have not chosen a gateway, the list opens. If you are signed out, the panel opens.',
    'Al pasar el puntero por el escudo verás el estado actual. Si no encuentras el icono, despliega los iconos ocultos de Plasma.': 'Hover over the shield to see the current status. If the icon is missing, expand the hidden icons in Plasma.',
    'Estados del escudo': 'Shield states',
    'Operación en curso': 'Operation in progress',
    'Sesión cerrada': 'Signed out',
    'Estado desconocido. Pulsa Actualizar para comprobarlo.': 'Unknown status. Click Refresh to check again.',
    'Cambiar la selección solo afecta a la próxima conexión. Ocultar el panel o salir de la aplicación mantiene el estado de la VPN.': 'Selecting another gateway only affects the next connection. Hiding the panel or quitting the app leaves the VPN unchanged.',
    'Entendido': 'Got it',
    'Preferencias': 'Preferences',
    'Idioma de la aplicación': 'App language',
    'Idioma del sistema': 'System language',
    'Notificar cambios de conexión': 'Notify me when the connection changes',
    'Ocultar cuenta, organización, red e IP en el panel': 'Hide account, organization, network and IP in the panel',
    'Guardar': 'Save',
    '¿Cerrar sesión?': 'Sign out?',
    'Versión instalada': 'Installed version',
    'Buscar actualizaciones': 'Check for updates',
    'Incluir versiones beta': 'Include beta releases',
    'Buscando actualizaciones…': 'Checking for updates…',
    'Ver versión en GitHub': 'View release on GitHub',
    'GitHub ha limitado las consultas. Inténtalo más tarde.': 'GitHub has limited requests. Try again later.',
    'No se pudo consultar GitHub. Vuelve a intentarlo.': 'Could not check GitHub. Please try again.',
    'No hay versiones publicadas.': 'No releases have been published.',
    'Aún no hay versiones estables publicadas.': 'No stable releases have been published yet.',
    'No hay una versión más reciente.': 'No newer version is available.',
    'Nueva versión disponible': 'New version available',
    'No se pudo abrir el navegador.': 'Could not open the browser.',
    'Buscar actualizaciones a diario y avisarme': 'Check daily and notify me about updates',
    'Actualizar ahora': 'Update now',
    'Las descargas solo se inician con tu autorización.': 'Downloads start only with your approval.',
    'Instalación manual desde GitHub.': 'Install manually from GitHub.',
    'Descargando y verificando…': 'Downloading and verifying…',
    'Esperando al instalador del sistema…': 'Waiting for the system installer…',
    'Descarga o verificación fallida. No se ha instalado nada.': 'Download or verification failed. Nothing was installed.',
    'No se pudo confirmar la instalación. Comprueba PackageKit o instala el paquete desde GitHub.': 'Could not confirm installation. Check PackageKit or install the package from GitHub.',
    'Vuelve a abrir la aplicación para usar la nueva versión.': 'Reopen the app to use the new version.',
    'Novedades': 'Release notes',
    'Falta la firma o la lista de sumas. Actualización bloqueada.': 'Missing signature or checksums. Update blocked.',
    'Se comprobarán la firma del proyecto y el SHA-256 antes de instalar. El sistema puede pedir autorización. Se guardarán las preferencias y se reiniciará la interfaz.': 'The project signature and SHA-256 will be checked before installation. The system may request authorization. Preferences will be saved and the app will restart.',
    'Comprobando la firma del proyecto…': 'Checking the project signature…',
    'Firma o sumas no válidas. Actualización bloqueada.': 'Invalid signature or checksums. Update blocked.',
    'Firma verificada. Descargando el paquete…': 'Signature verified. Downloading the package…',
}
