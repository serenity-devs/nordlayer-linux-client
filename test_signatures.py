"""Temporary, isolated test keys. No user keyring or network access."""
from pathlib import Path
import subprocess
import tempfile
from unittest.mock import patch

import releases


def run(*args):
    return subprocess.check_output(['gpg', '--no-options', '--homedir', str(home),
                                    '--batch', '--pinentry-mode', 'loopback',
                                    '--passphrase', '', *args])


version = '0.6.2'
manifest = ''.join('a' * 64 + '  ' + name + '\n' for name in releases.names(version)).encode()
with tempfile.TemporaryDirectory() as tmp:
    home = Path(tmp)
    try:
        run('--quick-gen-key', 'Ephemeral test <test@example.invalid>', 'ed25519', 'cert', '1d')
        primary = next(x.split(':')[9] for x in run('--with-colons', '--list-keys').decode().splitlines()
                       if x.startswith('fpr:'))
        run('--quick-add-key', primary, 'ed25519', 'sign', '1d')
        info = [x.split(':') for x in run('--with-colons', '--list-keys').decode().splitlines()]
        signer = [x[9] for x in info if x[0]=='fpr'][1]
        expiry = next(x[6] for x in info if x[0]=='sub')
        key = home/'test.gpg'
        key.write_bytes(run('--export', primary))
        policy = home/'policy'
        policy.write_text(f'{primary} {signer} {expiry}')
        sums = home/'SHA256SUMS'
        sums.write_bytes(manifest)
        signature = run('--armor', '--output', '-', '--detach-sign', str(sums))
        with patch.object(releases,'KEY',key), patch.object(releases,'POLICY',policy):
            assert releases.verify(manifest, signature, version)
            assert not releases.verify(manifest.replace(b'a', b'b', 1), signature, version)
            assert not releases.verify(manifest, b'', version)
            assert not releases.verify(manifest, signature, '0.6.3')
            assert not releases.verify(manifest + manifest, signature, version)
            policy.write_text(f'{primary} {signer} 1')
            assert not releases.verify(manifest, signature, version)
            policy.write_text(f'{primary} {primary} {expiry}')
            assert not releases.verify(manifest, signature, version)
    finally:
        subprocess.run(['gpgconf', '--homedir', str(home), '--kill', 'gpg-agent'], check=True)
print('Firma temporal válida, cambios, versión, identidad y caducidad correctos')
