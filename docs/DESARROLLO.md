# Desarrollo

Para trabajar desde el código fuente, instala las dependencias en una versión de Ubuntu o Debian que incluya Python 3.10 o posterior y los siguientes paquetes

    sudo apt install python3-pyqt6 python3-dbus python3-dbus.mainloop.pyqt6 python3-pexpect qt6-svg-plugins qt6-qpa-plugins dbus-daemon appstream desktop-file-utils rpm rpm2cpio cpio gpgv gnupg

En sistemas anteriores que no incluyan `qt6-svg-plugins` por separado, instala `libqt6svg6` en su lugar.

Ejecuta `./test.sh` para probar con un bus privado, pantalla virtual y cliente simulado. Ejecuta `./build.sh` para regenerar el .deb o `./build-rpm.sh` para el RPM en la carpeta `dist/` del proyecto. No hay scripts de instalación que inicien servicios o modifiquen NordLayer.

Para ejecutar el panel en desarrollo usa `/usr/bin/python3 -B main.py`. Ejecuta `/usr/bin/python3 -B test_signatures.py` para probar la firma con claves temporales. Antes de publicar comprueba la instalación mediante `./check-release.sh --rpm` tras generar ambos paquetes.

## Versiones

[GitHub Actions](https://github.com/serenity-devs/nordlayer-linux-client/actions/workflows/release.yml) ejecuta las pruebas y genera los dos paquetes en cambios de código. Los cambios exclusivamente en Markdown se omiten. Las 14 pruebas de instalación se ejecutan al subir una etiqueta, iniciar el flujo a mano o incluir `[full-ci]` en el mensaje del commit que se sube a main. Para generar archivos locales desde el último commit ejecuta `./prepare-release.sh`. Los resultados se guardan en `dist/release/`.

1. Actualiza `VERSION` con el número X.Y.Z, los ejemplos de ambos README y la primera entrada de versiones del XML de AppStream. Usa `type="development"` para una beta o `type="stable"` para una versión estable.
2. Guarda las notas en español e inglés en `docs/releases/X.Y.Z.md`. Sube el cambio a `main` y revisa las pruebas. Para preparar una entrega, crea y sube una etiqueta `vX.Y.Z` sobre el commit comprobado. La etiqueta será pública. El flujo rechaza etiquetas que no coincidan con `VERSION`.
3. Revisa el borrador en GitHub Releases. Comprueba las notas, el indicador de versión preliminar y los cuatro adjuntos. Con ambos instaladores, las fuentes y `SHA256SUMS` en la misma carpeta, ejecuta `sha256sum -c SHA256SUMS`. Sigue la [guía de firma](docs/FIRMAS.md) para añadir el quinto archivo, `SHA256SUMS.asc`, y comprueba la firma antes de publicar manualmente.
