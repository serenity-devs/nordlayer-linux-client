#!/usr/bin/python3
"""Sign a release manifest locally. Never publish releases."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile

import releases

REPO = 'serenity-devs/nordlayer-linux-client'
HOME = Path.home() / '.local/share/vpn-tray-signing/signing'
ROOT = Path(__file__).resolve().parent


def check_files(directory, version):
    data = (directory / 'SHA256SUMS').read_bytes()
    checks = releases.parse_manifest(data, version)
    for name in releases.names(version):
        path = directory / name
        if not path.is_file() or path.is_symlink() or path.stat().st_size > 64 * 1024 * 1024:
            raise ValueError(f'Archivo ausente o inesperado: {name}')
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if digest != checks[name]:
            raise ValueError(f'Suma incorrecta: {name}')
        print(digest, name)
    return data


def draft(tag):
    rows = json.loads(subprocess.check_output(
        ['gh', 'api', f'repos/{REPO}/releases?per_page=100']))
    row, = [r for r in rows if r['tag_name'] == tag and r['draft']]
    return row['id'], {a['name']: (int(a['id']), a['digest']) for a in row['assets']}


def sign(directory, version, remote):
    tag = 'v' + version
    if remote:
        release_id, assets = draft(tag)
        if set(assets) != {*releases.names(version), 'SHA256SUMS'}:
            raise ValueError('Revisa los adjuntos del borrador antes de firmar.')
        for name, (identifier, digest) in assets.items():
            path = directory / name
            with path.open('xb') as output:
                subprocess.run(['gh', 'api', '-H', 'Accept: application/octet-stream',
                                f'repos/{REPO}/releases/assets/{identifier}'],
                               stdout=output, check=True)
            if 'sha256:' + hashlib.sha256(path.read_bytes()).hexdigest() != digest:
                raise ValueError('La descarga no coincide con GitHub.')
    data = check_files(directory, version)
    signature = directory / 'SHA256SUMS.asc'
    if signature.exists() or signature.is_symlink():
        raise ValueError('Ya existe una firma. No se sobrescribirá.')
    primary, signer, _ = releases.POLICY.read_text().split()
    if not HOME.is_dir():
        raise ValueError('Falta el directorio privado de firma.')
    print('Clave pública:', primary, '\nDirectorio de revisión:', directory)
    if input(f'Revisa los paquetes y el origen del borrador. Escribe {tag} para firmar: ') != tag:
        raise SystemExit('Cancelado')
    if check_files(directory, version) != data:
        raise ValueError('El manifiesto ha cambiado.')
    signed = subprocess.check_output(
        ['gpg', '--no-options', '--homedir', str(HOME), '--armor', '--detach-sign',
         '--local-user', signer + '!', '--digest-algo', 'SHA256', '--output', '-'], input=data)
    if not releases.verify(data, signed, version):
        raise ValueError('La firma local no pasó la verificación.')
    with signature.open('xb') as output:
        output.write(signed)
    print('Firma verificada:', signature)
    if remote and input('¿Adjuntar al borrador de GitHub sin publicar? [s/N] ').strip().lower() == 's':
        if draft(tag) != (release_id, assets):
            raise ValueError('El borrador ha cambiado. Revisa los adjuntos.')
        subprocess.run(['gh', 'release', 'upload', tag, str(signature), '--repo', REPO], check=True)
        print('Firma adjuntada. Revisa la versión en GitHub antes de publicar.')


if __name__ == '__main__':
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--directory', type=Path, help='Carpeta con los cuatro archivos descargados. Sin acceso a GitHub.')
    args = parser.parse_args()
    version = (ROOT / 'VERSION').read_text().strip()
    try:
        if args.directory:
            sign(args.directory.resolve(), version, False)
        else:
            directory = ROOT / 'dist' / 'signing'
            directory.mkdir(parents=True, exist_ok=True)
            sign(Path(tempfile.mkdtemp(prefix=version + '-', dir=directory)), version, True)
    except (ValueError, OSError, subprocess.SubprocessError) as error:
        raise SystemExit(f'Firma detenida. {error}')
