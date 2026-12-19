"""Adapter for the English NordLayer 3.x command line."""
import os
import re
import subprocess
import pexpect

CLI = '/usr/bin/nordlayer'
ENV = dict(os.environ, LC_ALL='C.UTF-8', NO_COLOR='1')
ANSI = re.compile(r'\x1b\[[0-?]*[ -/]*[@-~]')

def client_problem():
    if not os.path.isfile(CLI):
        return 'missing'
    if not os.access(CLI, os.X_OK):
        return 'blocked'
    return None


def terminal_command():
    # Debian alternatives first, followed by common desktop terminals.
    for name, flag in [('x-terminal-emulator','-e'), ('konsole','-e'),
                       ('gnome-terminal','--'), ('kgx','--'),
                       ('xfce4-terminal','-x'), ('mate-terminal','-x'),
                       ('xterm','-e')]:
        path = '/usr/bin/' + name
        if os.access(path, os.X_OK):
            return path, [flag, CLI, 'login']
    return None


def run(*args):
    try:
        p = subprocess.run([CLI, *args], env=ENV, stdin=subprocess.DEVNULL,
                           capture_output=True, timeout=45 if args[0] in ('connect','disconnect') else 10,
                           text=True, errors='replace')
        return p.returncode, ANSI.sub('', p.stdout + '\n' + p.stderr)
    except subprocess.TimeoutExpired:
        return 1, 'Tiempo de espera agotado.'
    except OSError:
        return 1, 'No se pudo ejecutar /usr/bin/nordlayer.'

def state(code, output):
    s = output.lower()
    if re.search(r'^\s*(?:(?:login(?: status)?|logged in|error)\s*:\s*)?'
                 r'(?:not logged in|logged out|not authenticated|please log ?in)\b'
                 r'|^\s*(?:logged in|login(?: status)?)\s*:\s*(?:false|no)\b', s, re.M):
        return 'out'
    if code:
        return 'unknown'
    for label in [r'(?:vpn(?: connection)?|connection)(?: status| state)?', r'status', '']:
        prefix = label + r'\s*[:│|]\s*' if label else ''
        found = set(re.findall(r'^\s*' + prefix + r'(connected|disconnected|not connected|connecting|disconnecting|reconnecting)\b', s, re.M))
        if found:
            if len(found) != 1:
                return 'unknown'
            return {'connected':'on','not connected':'off','disconnected':'off'}.get(found.pop(),'pending')
    return 'unknown'

def details(output):
    names = {'Current network':'network','Gateway':'gateway',
             'Server address':'address','Protocol':'protocol'}
    data = {}
    for line in output.splitlines():
        label, _, value = line.partition(':')
        value = value.strip()
        if label in names:
            data[names[label]] = value
        elif label == 'Login':
            match = re.fullmatch(r'Logged in\s*\[([^\]]+)\]', value, re.I)
            if match:
                account, _, org = match[1].strip().partition(' ')
                data.update(account=account, org=org.strip())
            elif value:
                data['account'] = value
    return data

def gateways(output):
    rows = {}
    section = ''
    for line in output.splitlines():
        line = line.strip()
        if line.lower() in ('private gateways:', 'shared gateways:'):
            section = line.split()[0].lower()
            continue
        if '│' in line or '|' in line:
            parts = re.split(r'[│|]', line.rstrip('│|'))
        else:
            parts = re.split(r'\t+| {2,}', line)
        if len(parts) != 2:
            continue
        name, key = (part.strip() for part in parts)
        key = key.translate(dict.fromkeys(map(ord, '\u200b\u200c\u200d\u2060\ufeff')))
        if name.casefold() in ('name/country', 'name', 'country') and key.casefold() == 'id':
            continue
        if name and re.fullmatch(r'[a-zA-Z0-9_][a-zA-Z0-9_.-]*', key):
            rows[key] = (name, section)
    return rows

def select_gateway(rows, preferred):
    return preferred if preferred and preferred in rows else ''

def choice_dialog(choices):
    names = [name.strip().lower() for _,name in choices]
    if 'skip for now' in names:
        return '¿Configurar otro método para futuros accesos?', names.index('skip for now')
    if 'authenticator app' in names:
        return 'Selecciona el segundo factor', names.index('authenticator app')
    return 'Selecciona un método de acceso', 0

# Credentials go exclusively to the foreground prompt in a private pseudo terminal.
def login(org, ask, cancelled, program=CLI):
    if not org.strip() or org.startswith('-') or not org.isprintable():
        return False
    prompts = [
        r'(?i)select\s*\[number\]\s*:',
        r'(?i)\b(?:e-?mail(?: address)?|username)\s*[:*]',
        r'(?i)\bpassword\s*[:*]',
        r'(?i)(?:enter code from your authenticator|enter (?:a |your )?recovery code|(?:two.factor|2fa|authenticator|verification|authentication|one.time|totp|security|recovery)[^\r\n]{0,40}code)\s*[:*]',
        r'https://auth\.nordlayer\.com/[^\s\x1b]+(?=\s|\x1b)',
        pexpect.EOF, pexpect.TIMEOUT
    ]
    child = pexpect.spawn(program, ['login','-o',org], env=ENV, echo=False,
                          encoding='utf-8', codec_errors='replace', timeout=1)
    try:
        idle = 0
        while not cancelled.is_set():
            i = child.expect(prompts)
            if i == 5:
                child.close()
                return child.exitstatus == 0
            if i == 6:
                idle += 1
                if idle >= 120:
                    return False
                continue
            idle = 0
            history = ANSI.sub('', child.before)
            choices = re.findall(r'(?m)^\s*(\d+)[.:)]\s*([^\r\n]+)',history)
            if i == 0 and not choices:
                return False
            answer = ask(i, choices, child.after if i == 4 else '')
            if answer is None or cancelled.is_set():
                return False
            if i == 0 and answer not in {number for number, _ in choices}:
                return False
            if i != 4:
                if not answer or any(ord(c)<32 or ord(c)==127 for c in answer):
                    return False
                child.sendline(answer)
                del answer
        return False
    finally:
        if not child.closed:
            child.close(force=True)
