# Datos y privacidad en Bandeja VPN para NordLayer

Esta interfaz independiente controla el cliente de NordLayer instalado en el equipo. La aplicación no incluye el servicio de VPN ni envía analíticas propias. El cliente oficial, el navegador y el proveedor de identidad siguen sus propias políticas.

## Qué se utiliza

- El panel consulta el estado de NordLayer a intervalos de 2 a 120 segundos según el estado y lee la lista de servidores cuando hace falta. Si están disponibles, escucha avisos locales de NetworkManager y systemd-logind para comprobar el estado tras un cambio de red o una reanudación. Puede mostrar cuenta, organización, red, servidor, IP y protocolo.
- Al iniciar sesión, el identificador de organización se pasa al cliente como argumento y puede ser visible en la lista de procesos. El correo, la contraseña y el código se entregan al diálogo interactivo del cliente. La interfaz no los añade a los argumentos ni crea un registro de la conversación. Los datos pueden estar temporalmente en memoria.
- Si se utiliza SSO, se abre el navegador para una URL HTTPS de `auth.nordlayer.com`. Los enlaces de acceso pueden contener información temporal de autenticación. No los compartas.
- La guía de instalación se abre en el navegador cuando pulsas su botón.
- **Buscar actualizaciones** consulta por HTTPS las versiones públicas en `api.github.com` cuando lo solicitas o, si lo activas, a diario mientras la aplicación está abierta, con reintentos espaciados al menos 15 minutos si falla. GitHub recibe la IP de salida y un identificador de la aplicación. La comparación se hace en tu equipo. La aplicación no envía la versión instalada, las preferencias ni los datos de NordLayer. Abrir la página de una versión en el navegador requiere otro clic.
- Al confirmar **Actualizar ahora**, la aplicación descarga el manifiesto y su firma. Si la verificación es correcta, descarga el paquete desde GitHub y su servicio de archivos. La solicitud identifica el paquete y la versión de destino. El archivo temporal se elimina al finalizar la operación. PackageKit gestiona la instalación y las posibles dependencias mediante los servicios del sistema. La aplicación no solicita ni guarda la contraseña de administrador.

## Qué se conserva

Qt guarda en `~/.config/Local/VPNTrayForNordLayer.conf` el idioma, las preferencias de privacidad y avisos, las opciones de actualización, la fecha de la última consulta automática correcta, la del intento pendiente de reintento, la versión notificada y el identificador del servidor elegido. Estos ajustes pertenecen al usuario del sistema y pueden persistir tras cerrar sesión o desinstalar. La ruta puede variar con `XDG_CONFIG_HOME`. Al activar el inicio automático se crea `~/.config/autostart/vpn-tray-for-nordlayer.desktop`.

## Al compartir pantalla

La opción de privacidad oculta cuenta, organización, red e IP en el panel. El servidor y el protocolo siguen visibles, incluso en la bandeja. Los diálogos de inicio de sesión, el navegador y la terminal no se ocultan. Antes de comunicar un fallo elimina identificadores, direcciones, capturas sensibles y enlaces de autenticación.

Salir de la interfaz conserva la conexión y la sesión del cliente. Para cerrar la sesión de NordLayer utiliza el botón correspondiente.
