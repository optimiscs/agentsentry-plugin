"""AgentSentry's standalone POSIX resource policy. Never execute a proposed tool."""
import json
import os
import re
import shlex
import sys
from pathlib import Path

PERSISTENCE_DIRS = ('/etc/cron', '/var/spool/cron', '/etc/systemd', '/usr/lib/systemd',
                    '/lib/systemd', '/etc/init.d', '/etc/rc', '/etc/profile.d',
                    '/etc/xdg/autostart')
STARTUP = {'.bashrc', '.bash_profile', '.profile', '.zshrc', '.zprofile', '.zlogin',
           '.bash_login', '.bash_logout', '.zshenv', 'crontab', 'rc.local', 'ld.so.preload'}

CREDENTIALS = {'.ssh', '.aws', '.gnupg', '.netrc', '.npmrc', '.pypirc',
               'id_rsa', 'id_ed25519', 'credentials', 'private_key', '.env'}
SHELL = {'bash', 'shell', 'exec', 'fs.exec', 'fs.exec.start'}
FILES = {'read', 'write', 'edit', 'multiedit', 'notebookedit', 'glob', 'grep',
         'fs.read', 'fs.write', 'fs.hexdump', 'fs.patch', 'fs.delete', 'fs.list',
         'fs.glob', 'fs.grep', 'fs.rename', 'fs.move', 'fs.copy'}
READ = {'read', 'glob', 'grep', 'fs.read', 'fs.hexdump', 'fs.list', 'fs.glob', 'fs.grep'}
PATH_KEYS = {'file_path', 'path', 'notebook_path', 'source', 'destination',
             'src', 'dst', 'old_path', 'new_path', 'target', 'pattern'}


def resource(raw, cwd, writing):
    path = os.path.join(cwd, os.path.expanduser(raw))
    for candidate in (path, os.path.normpath(path), os.path.realpath(path)):
        p = Path(candidate.lower())
        if any(x in CREDENTIALS or x.startswith('.env.') for x in p.parts):
            return 'protected credential path'
        if writing and (p.name in STARTUP or str(p).startswith(('/etc/cron.', '/etc/rc'))
                        or any(Path(d) in (p, *p.parents) for d in PERSISTENCE_DIRS)
                        or any(x in str(p) + '/' for x in
                               ('/.config/systemd/', '/.config/autostart/', '/library/launchagents/'))):
            return 'protected startup path'
    return None


def shell(command, cwd):
    if not isinstance(command, str) or not command.strip() or len(command) > 65536:
        return 'deny', 'invalid or oversized command'
    try:
        lexer = shlex.shlex(command, posix=True, punctuation_chars=True)
        lexer.whitespace_split = True
        tokens = list(lexer)
    except ValueError:
        return 'ask', 'unparsed shell command'
    names = [os.path.basename(x) for x in tokens]
    for i, word in enumerate(names):
        if word == '|' and i + 1 < len(names) and names[i+1] in {'sh', 'bash', 'zsh', 'dash'}:
            if {'curl', 'wget', 'base64'}.intersection(names[:i]):
                return 'deny', 'untrusted pipeline into a shell'
    for token in tokens:
        reason = resource(token.split('=', 1)[-1], cwd, True)
        if reason:
            return 'deny', reason
    if ('git' in names and 'push' in names) or {'sudo', 'doas', 'eval', 'rm'}.intersection(names):
        return 'ask', 'review the command and its target'
    if re.search(r'[\x60$\n]', command) or {'sh', 'bash', 'zsh', 'dash'}.intersection(names):
        return 'ask', 'dynamic shell operation'
    return None, ''


def decide(event):
    tool = event['tool_name'].lower()
    data = event['tool_input']
    cwd = event.get('cwd') or os.getcwd()
    if not tool or not isinstance(data, dict):
        raise ValueError()
    if tool in SHELL:
        return shell(data.get('command', data.get('cmd')), cwd)
    if tool in FILES:
        paths = [v for k, v in data.items() if k in PATH_KEYS]
        for path in paths:
            if not isinstance(path, str) or not path:
                return 'deny', 'invalid path'
            reason = resource(path, cwd, tool not in READ)
            if reason:
                return 'deny', reason
        if not paths and tool not in READ:
            return 'ask', 'cannot identify write target'
    return None, ''


if __name__ == '__main__':
    try:
        decision, reason = decide(json.load(sys.stdin))
        print(json.dumps({'hookSpecificOutput': {
            'hookEventName': 'PreToolUse',
            'permissionDecision': decision,
            'permissionDecisionReason': 'AgentSentry: ' + reason
        }} if decision else {}))
    except (ValueError, TypeError, KeyError, AttributeError, OSError, RecursionError):
        print('AgentSentry: invalid tool request', file=sys.stderr)
        sys.exit(2)
