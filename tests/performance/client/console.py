"""Only sample the macOS lock flag. Never save console names or IORegistry data."""
import json
import re
import subprocess
import time

from tests.e2e.client import lab


def state(raw):
    locks = set(re.findall(rb'"IOConsoleLocked"\s*=\s*(Yes|No)\b', raw))
    if b'Yes' in locks or re.search(rb'"CGSSessionScreenIsLocked"\s*=\s*Yes\b', raw):
        return 'locked'
    return 'open' if locks == {b'No'} else 'unknown'


def sample():
    try:
        return state(subprocess.check_output(
            ['/usr/sbin/ioreg', '-n', 'Root', '-d1', '-l', '-w0'],
            env={}, timeout=2, stderr=subprocess.DEVNULL))
    except (OSError, subprocess.SubprocessError):
        return 'unknown'


def launch(command, env, parent, prefix):
    before = set(parent.glob(prefix+'*'))
    samples = [(time.time_ns(), sample())]
    if samples[0][1] != 'open':
        raise SystemExit('Console locked or unavailable. No trial started.')
    with subprocess.Popen(command, env=env) as process:
        # Let an interrupted trial log out and save normally.
        while True:
            try:
                code = process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                samples.append((time.time_ns(), sample()))
            else:
                samples.append((time.time_ns(), sample()))
                break
    created = set(parent.glob(prefix+'*')) - before
    if len(created) != 1:
        if code:
            raise subprocess.CalledProcessError(code, command)
        raise ValueError('Expected exactly one new trial folder')
    folder, = created
    lab.owned(folder, directory=True, private=True)
    lab.save(folder/'console.json', dict(folder=folder.name, samples=samples))
    if code:
        raise subprocess.CalledProcessError(code, command)
    if not verified(folder):
        raise SystemExit('Console unavailable during this trial. Review and rerun.')


def continuous(record, name):
    assert record['folder'] == name
    samples = record['samples']
    assert len(samples) >= 2
    times = [t for t, _ in samples]
    return (all(type(t) is int and flag == 'open' for t, flag in samples)
            and times[-1] - times[0] >= 600_000_000_000
            and all(0 < b-a <= 10_000_000_000 for a, b in zip(times, times[1:])))


def verified(folder):
    path = lab.owned(folder.absolute()/'console.json', private=True)
    return continuous(json.loads(path.read_text()), folder.name)
