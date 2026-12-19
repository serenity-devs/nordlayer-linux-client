# Comprobación de firmas · Verifying releases

La firma OpenPGP de `SHA256SUMS` cubre los dos instaladores y el archivo de fuentes creado por el proyecto. Quedan fuera las notas y los archivos adicionales que genera GitHub. Comprueba la huella de la clave pública por un canal de confianza independiente. La primera instalación y la actualización desde la 0.6.1 necesitan esta verificación manual.

The OpenPGP signature covers the project DEB, RPM and source archive through `SHA256SUMS`. Before first use, verify the primary fingerprint through a separate trusted channel. Save the [public key](../release-key.gpg), both checksum files and your installer in the same directory. Stop if either check fails.

**VPN Tray for NordLayer** · `A576 ED42 281D AB82 8611 BACB B00B 74B2 15AE 8194`

Guarda [release-key.gpg](../release-key.gpg), SHA256SUMS, SHA256SUMS.asc y el instalador en una carpeta vacía. Para el DEB de la 0.6.2, verifica la huella y después ejecuta los dos controles juntos. Cambia el nombre si has descargado el RPM.

    gpg --show-keys --fingerprint release-key.gpg
    gpgv --keyring "$PWD/release-key.gpg" SHA256SUMS.asc SHA256SUMS &&
      grep -F '  vpn-tray-for-nordlayer_0.6.2_all.deb' SHA256SUMS | sha256sum --strict -c -

El resultado debe mostrar una firma válida y el archivo esperado con su suma correcta. En algunas distribuciones el ejecutable se llama `gpgv2`. La aplicación comprueba además la subclave autorizada y su fecha límite. Estas firmas no equivalen a firmar el repositorio APT o a la firma nativa de un RPM.

## Para responsables de publicación

1. Confirma la etiqueta, el commit revisado y el resultado de las pruebas. Comprueba el contenido de los paquetes antes de autorizar su firma. Una suma calculada por el mismo servidor no garantiza el origen.
2. Con GitHub CLI autenticado y permisos de escritura, ejecuta `./sign-release.py` desde la copia de confianza de la versión. El asistente descarga los cuatro adjuntos del borrador a una carpeta nueva en `dist/signing/`, comprueba sus sumas y espera la confirmación de la etiqueta.
3. También puedes descargar los cuatro adjuntos manualmente en una carpeta vacía y ejecutar `./sign-release.py --directory /ruta/a/la/carpeta`. Esta modalidad funciona sin GitHub CLI y no accede a GitHub.
4. Introduce la contraseña en el diálogo de GPG. La firma se guarda en `SHA256SUMS.asc`. El modo conectado permite adjuntarla con confirmación. En el modo local, adjunta solo ese archivo al borrador. Nunca adjuntes claves privadas ni copias de recuperación.
5. Comprueba los cinco archivos y la firma de nuevo antes de publicar. Si cambia un archivo, revisa y vuelve a firmar el conjunto completo desde una carpeta nueva. El asistente no publica versiones.

La subclave vence el 18 de diciembre de 2028 a las 20:17 UTC. Prepara la renovación con antelación. Publica una versión de transición firmada por la subclave vigente que incluya el nuevo llavero y la nueva política de confianza. Si la clave se compromete, detén la distribución, revócala y comunica por un canal independiente cómo reinstalar una versión verificada. La aplicación no consulta servidores de revocación.
