# Bandeja VPN para NordLayer

**Beta 0.6.2** · [English](docs/README.en.md) · [Privacidad](docs/PRIVACIDAD.md) · [Incidencias](https://github.com/serenity-devs/nordlayer-linux-client/issues)

Consulta de un vistazo si estás conectado, elige entre servidores privados y compartidos y controla la VPN desde la bandeja del sistema.

Interfaz gráfica independiente y no oficial para el cliente NordLayer. La versión 0.3.0 se probó en KDE Plasma 6 sobre Ubuntu 26.04. La integración con otros escritorios utiliza Qt 6 y se ha comprobado con bandejas simuladas. El acceso a la VPN requiere una cuenta de NordLayer.

![Panel de conexión con datos de ejemplo](docs/screenshots/connected-es.png)

## Instalación

Elige el paquete de tu distribución en [Releases](https://github.com/serenity-devs/nordlayer-linux-client/releases). Las versiones en desarrollo de esta rama pueden adelantarse a la última descarga publicada. Cada formato usa el mismo archivo para todas sus arquitecturas. Es necesario tener las bibliotecas de Qt y el cliente de NordLayer correspondiente al equipo para conectar.

| Distribución | Formato | Arquitecturas incluidas en las pruebas automáticas |
|---|---|---|
| Ubuntu 24.04 y 26.04 | DEB | AMD64, ARM64 |
| Debian 12 | DEB | AMD64, i386, ARMv7 (emulado) |
| Debian 13 | DEB | AMD64, ARM64 |
| Fedora 43 | RPM | AMD64 |
| Fedora 44 y openSUSE Tumbleweed | RPM | AMD64, ARM64 |

Consulta los [resultados de las pruebas](https://github.com/serenity-devs/nordlayer-linux-client/actions/workflows/release.yml) para cada versión. Se usan contenedores, una pantalla virtual y un cliente simulado. La conexión real se ha probado en KDE Plasma sobre Ubuntu AMD64. Ubuntu 22.04 queda fuera por la dependencia de D-Bus para PyQt6.

### Fedora y openSUSE Tumbleweed

A partir de la 0.6.0, descarga el RPM desde la publicación del proyecto. En su carpeta, utiliza el comando de tu distribución.

**Fedora**

    sudo dnf install ./vpn-tray-for-nordlayer-0.6.2-1.noarch.rpm

**openSUSE Tumbleweed**

    sudo zypper install ./vpn-tray-for-nordlayer-0.6.2-1.noarch.rpm

Comprueba la firma de las sumas antes de instalar el RPM. Para quitar la interfaz usa `sudo dnf remove vpn-tray-for-nordlayer` o `sudo zypper remove vpn-tray-for-nordlayer`.

### Ubuntu y Debian

Para generar el instalador en Ubuntu o Debian con las dependencias disponibles, ejecuta desde una terminal de usuario

    git clone https://github.com/serenity-devs/nordlayer-linux-client.git
    cd nordlayer-linux-client
    ./build.sh
    sudo apt install ./dist/vpn-tray-for-nordlayer_0.6.2_all.deb

Si ya tienes el paquete, abre una terminal en su carpeta y ejecuta

    sudo apt install ./vpn-tray-for-nordlayer_0.6.2_all.deb

El paquete puede instalarse sin Plasma, Konsole ni el cliente de NordLayer. Si falta `/usr/bin/nordlayer`, el panel enlaza con la [guía del fabricante](https://help.nordlayer.com/docs/installing-on-linux). Sigue las instrucciones del fabricante para instalar el cliente y pulsa **Actualizar**. La aplicación no instala el cliente oficial ni añade repositorios. Se recomienda el cliente 3.5 o superior. Las respuestas de referencia son de la versión 3.6.1.

Abre **Bandeja VPN para NordLayer** desde el menú de aplicaciones con tu usuario habitual. No ejecutes la aplicación ni NordLayer como administrador. Para ejecutar desde las fuentes con las dependencias instaladas, usa `/usr/bin/python3 -B main.py`. El arranque automático requiere el paquete instalado.

## Escritorio y bandeja

- **KDE Plasma** conserva el clic izquierdo o central para abrir el panel y el derecho para conectar o desconectar sin confirmación. La tecla de menú contextual puede enviar la misma petición.
- **Otros escritorios** usan la bandeja de Qt cuando está disponible. Según el escritorio, pulsa el icono o abre su menú para mostrar el panel o cambiar la conexión. Algunos escritorios requieren una extensión para los indicadores.
- **Sin bandeja** la aplicación abre la ventana incluso con el inicio automático. La X minimiza la ventana. Vuelve a abrir la aplicación para recuperar el panel. Para terminar el proceso pulsa **Salir de la app**.
- **Terminal** usa preferentemente `x-terminal-emulator`. Si no hay una terminal compatible, ejecuta `nordlayer login` en la que uses normalmente.

El comando es `vpn-tray-for-nordlayer`. Si todavía usas el antiguo paquete `nordlayer-tray`, desactiva su inicio automático y sal de la interfaz antes de instalar. APT sustituye la interfaz antigua. Al cambiar de nombre de paquete se usan preferencias nuevas y conserva la sesión del cliente oficial.

## Preferencias

Pulsa **Preferencias** para seleccionar español, inglés o el idioma del sistema. El idioma predeterminado sigue las preferencias del escritorio y utiliza inglés si no encuentra un idioma compatible. Al guardar, la interfaz cambia sin reiniciar. Los nombres de los servidores y la consola de NordLayer conservan su idioma original.

Puedes configurar el inicio con el escritorio, las notificaciones de cambios de conexión y la ocultación de cuenta, organización, red e IP en el panel. El nombre del servidor y el protocolo permanecen visibles. El ajuste solo afecta al panel de estado. No oculta los datos que introduces al iniciar sesión.

### Actualizaciones de la interfaz

En **Preferencias**, pulsa **Buscar actualizaciones**. Por defecto se comparan las versiones estables de las 100 publicaciones más recientes de GitHub. Marca **Incluir versiones beta** para ver también las preliminares. **Buscar actualizaciones a diario y avisarme** es opcional, viene desactivado y solo consulta mientras la aplicación está abierta. Pulsa **Guardar** para conservar la selección. Los avisos de versión son independientes de los de conexión.

Pulsa **Novedades** para leer las notas en tu idioma. El tamaño indicado corresponde al instalador para tu sistema. Las notas proceden de GitHub y se muestran como texto sin cargar contenido externo.

**Actualizar ahora** pide confirmación. Desde la 0.6.2, la aplicación comprueba la firma OpenPGP de `SHA256SUMS` con la clave pública incorporada y verifica el archivo de la versión elegida antes de iniciar PackageKit. Si falta la firma, ha caducado la subclave o los archivos han cambiado, la actualización se bloquea. Los paquetes no llevan firmas nativas de DEB o RPM. Consulta la [guía de verificación](docs/FIRMAS.md) antes de instalarlos manualmente.

PackageKit solicita la autorización del escritorio cuando corresponde. La interfaz guarda las preferencias y se reinicia al confirmar la instalación. Este proceso no ordena desconectar la VPN. Las versiones anteriores a la 0.6.1 requieren instalación manual. La 0.6.1 comprueba SHA-256 pero todavía no verifica la firma.

![Preferencias de la aplicación](docs/screenshots/preferences-es.png)

## Uso

Pulsa **Ayuda** o **F1** para consultar los controles y los estados de la bandeja. Con la VPN conectada, el panel muestra la cuenta, la organización, la red, el servidor, su dirección y el protocolo. Los datos se actualizan con el estado de NordLayer. En la bandeja solo se resumen el estado, el servidor y el protocolo.

- El escudo con marca verde indica VPN conectada, la cruz roja indica desconexión, el reloj ámbar indica actividad, la exclamación gris indica sesión cerrada y la naranja indica estado desconocido. La app consulta el cliente cada cinco segundos y vuelve a comprobarlo antes de cambiar la VPN.
- **Iniciar sesión** solicita la organización y sigue las preguntas del cliente en inglés. Si NordLayer ofrece añadir SMS después del segundo factor, la opción inicial es «Omitir por ahora». Confirma la opción deseada. Si el asistente no reconoce una pregunta, cancela y usa **Iniciar sesión en la terminal**. Un inicio por navegador puede requerir volver al cliente oficial. No inicies dos autenticaciones al mismo tiempo.
- Elige un servidor en **Privados** o **Compartidos**, incluso si solo hay uno. Sin una elección previa, el clic derecho abre el selector si la VPN está desconectada. La última elección se recuerda para tu usuario de Linux, incluso al reiniciar. Puedes cambiarla en cualquier momento sin interrumpir la VPN activa. Si el servidor desaparece, tendrás que elegir otro. Se guarda el identificador elegido en la configuración local de Qt. Pulsa **Actualizar** para volver a leer la lista. El selector es el destino de la próxima conexión y puede diferir del servidor activo.
- Cuando hay bandeja, cerrar la ventana oculta el panel. **Salir de la app** conserva el estado de la VPN. **Cerrar sesión** solicita el cierre de sesión en NordLayer y podría cortar la conexión. El arranque opcional lanza solo la interfaz, sin cambiar las preferencias de NordLayer.
- Las credenciales y los códigos se envían a las preguntas interactivas del cliente. La aplicación no los escribe en disco ni los pasa por argumentos. No envíes contraseñas, códigos, enlaces de autenticación ni datos internos al informar de problemas.

## Verificación y desinstalación

Para verificar la sesión usa `nordlayer status`. Si hace falta, inicia sesión con `nordlayer login`. Consulta `nordlayer gateways` para identificar el servidor. Prueba los cambios de conexión solo si puedes interrumpir el acceso a la red corporativa.

Para desinstalar, desmarca el inicio automático, sal de la aplicación y ejecuta `sudo apt remove vpn-tray-for-nordlayer`. Las preferencias personales quedan en `~/.config/Local/VPNTrayForNordLayer.conf` con la configuración estándar de Qt.

## Desarrollo

Para trabajar desde el código fuente, instala las dependencias en una versión de Ubuntu o Debian que incluya Python 3.10 o posterior y los siguientes paquetes

    sudo apt install python3-pyqt6 python3-dbus python3-dbus.mainloop.pyqt6 python3-pexpect qt6-svg-plugins qt6-qpa-plugins dbus-daemon appstream desktop-file-utils rpm rpm2cpio cpio gpgv gnupg

En sistemas anteriores que no incluyan `qt6-svg-plugins` por separado, instala `libqt6svg6` en su lugar.

Ejecuta `./test.sh` para probar con un bus privado, pantalla virtual y cliente simulado. Ejecuta `./build.sh` para regenerar el .deb o `./build-rpm.sh` para el RPM en la carpeta `dist/` del proyecto. No hay scripts de instalación que inicien servicios o modifiquen NordLayer.

## Versiones

[GitHub Actions](https://github.com/serenity-devs/nordlayer-linux-client/actions/workflows/release.yml) ejecuta las pruebas y genera los dos paquetes en cambios de código. Los cambios exclusivamente en Markdown se omiten. Las 14 pruebas de instalación se ejecutan al subir una etiqueta, iniciar el flujo a mano o incluir `[full-ci]` en el mensaje del commit que se sube a main. Para generar archivos locales desde el último commit ejecuta `./prepare-release.sh`. Los resultados se guardan en `dist/release/`.

1. Actualiza `VERSION` con el número X.Y.Z, los ejemplos de ambos README y la primera entrada de versiones del XML de AppStream. Usa `type="development"` para una beta o `type="stable"` para una versión estable.
2. Guarda las notas en español e inglés en `docs/releases/X.Y.Z.md`. Sube el cambio a `main` y revisa las pruebas. Para preparar una entrega, crea y sube una etiqueta `vX.Y.Z` sobre el commit comprobado. La etiqueta será pública. El flujo rechaza etiquetas que no coincidan con `VERSION`.
3. Revisa el borrador en GitHub Releases. Comprueba las notas, el indicador de versión preliminar y los cuatro adjuntos. Con ambos instaladores, las fuentes y `SHA256SUMS` en la misma carpeta, ejecuta `sha256sum -c SHA256SUMS`. Sigue la [guía de firma](docs/FIRMAS.md) para añadir el quinto archivo, `SHA256SUMS.asc`, y comprueba la firma antes de publicar manualmente.

## Licencias

El código, los iconos propios, las capturas y la documentación del proyecto se distribuyen bajo [GNU GPL versión 3](LICENSE) (GPL-3.0-only). Solo el XML de AppStream se dedica al dominio público mediante [CC0 1.0](LICENSES/CC0-1.0.txt). El cliente oficial se instala por separado. Este proyecto independiente no está afiliado a NordLayer ni cuenta con su aval.
