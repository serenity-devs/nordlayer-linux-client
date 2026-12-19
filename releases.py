"""Verify the detached OpenPGP signature with the bundled project key only."""
import hashlib
from pathlib import Path
import re
import subprocess
import tempfile
import time

HERE = Path(__file__).resolve().parent
KEY = HERE / 'release-key.gpg'
POLICY = HERE / 'release-key.txt'
NAME = 'vpn-tray-for-nordlayer'


def names(version):
    if not re.fullmatch(r'[0-9]+\.[0-9]+\.[0-9]+', version):
        raise ValueError('Invalid version')
    return (f'{NAME}_{version}_all.deb', f'{NAME}-{version}-1.noarch.rpm',
            f'{NAME}_{version}.tar.gz')


def parse_manifest(data, version):
    if not 0 < len(data) <= 4096:
        raise ValueError
    lines = data.decode('ascii').splitlines()
    expected = names(version)
    if len(lines) != len(expected):
        raise ValueError
    entries = {}
    for line in lines:
        digest, sep, filename = line.partition('  ')
        if not sep or not re.fullmatch('[a-f0-9]{64}', digest) or filename not in expected:
            raise ValueError
        entries[filename] = digest
    if len(entries) != len(expected):
        raise ValueError
    return entries


def verify(data, signature, version):
    """Return verified digests, or an empty mapping on any error."""
    try:
        entries = parse_manifest(data, version)
        if not 0 < len(signature) <= 16384:
            return {}
        primary, signer, expiration = POLICY.read_text('ascii').split()
        if int(expiration) <= time.time():
            return {}
        with tempfile.TemporaryDirectory() as tmp:
            sig = Path(tmp) / 'SHA256SUMS.asc'
            sig.write_bytes(signature)
            cmd = '/usr/bin/gpgv' if Path('/usr/bin/gpgv').is_file() else '/usr/bin/gpgv2'
            result = subprocess.run([cmd, '--homedir', tmp, '--keyring', str(KEY),
                                     '--status-fd', '1', str(sig), '-'],
                                    input=data, capture_output=True, timeout=10)
        if result.returncode:
            return {}
        status = [line.split() for line in result.stdout.decode('utf-8').splitlines()]
        valid = [s for s in status if s[:2] == ['[GNUPG:]', 'VALIDSIG']]
        if len(valid) != 1 or len(valid[0]) != 12:
            return {}
        fields = valid[0]
        if (fields[2] != signer or fields[-1] != primary or fields[9] not in ('8', '9', '10')
                or fields[10] != '00' or int(fields[4]) > time.time() + 300):
            return {}
        if any(s[1] in ('EXPKEYSIG', 'EXPSIG', 'REVKEYSIG', 'BADSIG', 'ERRSIG')
               for s in status if len(s) > 1):
            return {}
        return entries
    except (OSError, ValueError, subprocess.SubprocessError):
        return {}


def matches(data, asset):
    return bool(data and len(data) == asset[2] and hashlib.sha256(data).hexdigest() == asset[1])
