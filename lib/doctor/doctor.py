#!/usr/bin/env python3
"""Bounded, read-only local diagnostics; uncertain observations stay unknown."""
import json
import os
import re
import signal
import selectors
import time
import shutil
import stat
import subprocess
import sys

TIMEOUT = 1.5


def run(argv, env=None, with_status=False):
    """Bound execution and captured output, including subprocess descendants."""
    process = None
    selector = None
    completed = False
    try:
        process = subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                   stderr=subprocess.DEVNULL, start_new_session=True, env=env)
        selector = selectors.DefaultSelector()
        selector.register(process.stdout, selectors.EVENT_READ)
        deadline = time.monotonic() + TIMEOUT
        chunks, size = [], 0
        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                return None
            events = selector.select(remaining)
            if not events:
                return None
            data = os.read(process.stdout.fileno(), 8192)
            if not data:
                break
            size += len(data)
            if size > 1024 * 1024:
                return None
            chunks.append(data)
        remaining = max(0, deadline - time.monotonic())
        status = process.wait(timeout=remaining)
        if status != 0 and not with_status:
            return None
        result = b''.join(chunks).decode('utf-8')
        completed = True
        return (status, result) if with_status else result
    except (OSError, UnicodeError, subprocess.TimeoutExpired):
        return None
    finally:
        if selector:
            selector.close()
        if process:
            if not completed:
                try:
                    os.killpg(process.pid, signal.SIGKILL)
                except OSError:
                    pass
            if process.stdout:
                process.stdout.close()
            try:
                process.wait(timeout=0.2)
            except subprocess.TimeoutExpired:
                pass


def registration(box, agent):
    if not re.fullmatch(r'[a-z][a-z0-9-]*', agent or ''):
        return 'unknown (set LETTERBOX_AGENT)'
    if not os.environ.get('REX_BLOCK'):
        return 'unknown (caller unavailable)'
    path = os.environ.get('LETTERBOX_REX_REGISTRY') or os.path.join(box, 'rex-agents.tsv')
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK | getattr(os, 'O_NOFOLLOW', 0))
        with os.fdopen(fd, 'rb') as f:
            info = os.fstat(f.fileno())
            if not stat.S_ISREG(info.st_mode) or info.st_size > 1024 * 1024:
                return 'unknown (invalid registration file)'
            data = f.read(1024 * 1024 + 1)
        if len(data) > 1024 * 1024:
            return 'unknown (registration too large)'
        rows = [line.split('\t') for line in data.decode('utf-8').splitlines()]
        matches = [r for r in rows if r and r[0] == agent]
        if not matches:
            return 'not registered (run letterbox rex register %s)' % agent
        if len(matches) != 1 or len(matches[0]) < 2:
            return 'unknown (invalid registration)'
        block = matches[0][1]
        pattern = r'block:[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}'
        if not re.fullmatch(pattern, block):
            return 'unknown (invalid registration)'
    except FileNotFoundError:
        return 'not registered (run letterbox rex register %s)' % agent
    except (OSError, UnicodeError):
        return 'unknown (registration unreadable)'
    current = os.environ.get('REX_BLOCK', '')
    if not re.fullmatch(pattern, current):
        return 'unknown (caller unavailable)'
    binary = os.environ.get('REX_BIN_PATH')
    if not binary and os.environ.get('REX_BIN_DIR'):
        binary = os.path.join(os.environ['REX_BIN_DIR'], 'rex')
    if not binary:
        mac = os.path.expanduser('~/Library/Application Support/com.superlogical.rex/RexServer/Versions/Current/Rex Server.app/Contents/MacOS/rex')
        binary = mac if os.access(mac, os.X_OK) else shutil.which('rex')
    if not binary:
        return 'unknown (rex unavailable)'
    observed = run([binary, '--autostart=false', '--timeout', '1s', '--color', 'never', 'block', 'inspect', block, '--json'], with_status=True)
    if observed is None:
        return 'unknown (rex unavailable)'
    if observed[0] == 3:
        return 'stale (run letterbox rex register %s from its pane)' % agent
    if observed[0] != 0:
        return 'unknown (rex tree unavailable)'
    if current != block:
        return 'mismatch (registered block live; caller differs)'
    return 'ok'


def desk():
    launcher = shutil.which('letterbox-desk')
    if not launcher:
        return 'not found on PATH (installation unknown)'
    raw = run([launcher, 'health', '--json'])
    try:
        data = json.loads(raw)
        if data.get('schema') != 'letterbox-desk.health.v1':
            raise ValueError()
        listener, ring, pin = (data[k] for k in ('listener', 'ring', 'pin'))
        if listener not in ('running', 'down', 'unknown') or ring not in ('ok', 'cannot_ring', 'unknown', 'not_configured') or pin not in ('ok', 'helper_changed', 'doorbell_changed', 'no_doorbell', 'unknown'):
            raise ValueError()
        return 'listener %s; ring %s; pin %s' % (listener, ring, pin)
    except (TypeError, KeyError, ValueError, AttributeError):
        return 'unknown (health unavailable)'


def bridge():
    binary, root = os.environ.get('ALB_BINARY', ''), os.environ.get('ALB_ROOT', '')
    if not (os.path.isabs(binary) and os.path.isabs(root)):
        return 'unknown (set absolute ALB_BINARY and ALB_ROOT)'
    if not os.path.isfile(binary) or not os.access(binary, os.X_OK):
        return 'unknown (configured bridge executable unavailable)'
    raw = run([binary, '--health', '--json', '--root', root])
    try:
        data = json.loads(raw)
        if not isinstance(data, dict) or data.get('schema') != 'alb.health.v1':
            raise ValueError()
        state, age = data['state'], data['heartbeat_age_seconds']
        if state not in ('running', 'down', 'not_installed', 'unknown'):
            raise ValueError()
        if age is not None and (type(age) is not int or age < 0):
            raise ValueError()
        if (state in ('running', 'down') and age is None) or (state == 'not_installed' and age is not None):
            raise ValueError()
        suffix = '; heartbeat %ss ago' % age if age is not None else '; heartbeat age unknown'
        return state + suffix
    except (TypeError, ValueError, KeyError, AttributeError):
        return 'unknown (bridge health unavailable)'


def main():
    mode, box, agent = sys.argv[1:]
    reg = registration(box, agent)
    if mode == 'check':
        if reg != 'ok' and not reg.startswith('unknown'):
            print('registration: ' + reg)
        return
    print('registration: ' + reg, flush=True)
    print('phone relay: ' + bridge(), flush=True)
    print('Desk: ' + desk(), flush=True)


if __name__ == '__main__':
    main()
