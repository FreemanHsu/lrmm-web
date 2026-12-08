"""Root-owned T636 launcher: private tunnels, PID-bound lease, exactly one run.

No gameplay unless --execute is explicit. Never retry an existing output.
The child execs the reviewed driver, retaining the PID recorded in its lease.
"""
import asyncio
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
PREFIX = ROOT / 'var/t636'


def child():
    sys.path.insert(0, str(ROOT / 'tests/browser'))
    import test_inventory_swap_recovery as d
    head = d.t.head()
    paths = dict(baseline_report=ROOT/'docs/evidence/t634-inventory-swap-actual01/report.json',
        baseline_terminal=ROOT/'docs/evidence/t634-offline-final-state-01.json',
        baseline_proof=ROOT/'docs/evidence/t634-root-verification-01.json',
        offline_state=Path(str(PREFIX)+'-fresh-offline-01.json'),
        root_lease=Path(str(PREFIX)+'-root-lease-01.json'))
    invocation = Path(str(PREFIX)+'-invocation-01.json')
    assert not any(p.exists() for p in (paths['offline_state'], paths['root_lease'], invocation))
    async def fresh():
        bridge = d.old.StandaloneBridge()
        state = bridge.state()
        d.t.offline(state, 249)
        return state
    paths['offline_state'].write_text(json.dumps(asyncio.run(fresh()), indent=2)+'\n')
    lease = dict(owner='root',status='active',character='1707120702',slot=2,
        source_commit=head,loaded_gateway_commit=head,probe_pid=os.getpid(),before_offline_epoch=249,
        account_ref='configured test account (not emitted)',baseline_source_commit=d.BASE_COMMIT,
        purpose='T636 one swap source85 cut and automatic recovery; root owns this process',
        expected_end='one swap, recovered full assets and prior unknown receipt, normal logout; no replay')
    lease.update({k+'_sha256':d.sha(v) for k,v in paths.items() if k != 'root_lease'})
    paths['root_lease'].write_text(json.dumps(lease,indent=2)+'\n')
    args = [str(ROOT/'.venv/bin/python'),'-B',str(ROOT/'tests/browser/test_inventory_swap_recovery.py'),
        '--execute-inventory-swap-recovery','--exclusive-root-lease',
        '--source-commit',head,'--loaded-gateway-commit',head,'--source-digest',d.digest(d.hashes()),
        '--before-epoch','249','--probe-pid',str(os.getpid()),'--baseline-source-commit',d.BASE_COMMIT,
        '--output','var/t636-swap-recovery-actual01']
    for name,path in paths.items():
        args += ['--'+name.replace('_','-'),str(path),'--'+name.replace('_','-')+'-sha256',d.sha(path)]
    invocation.write_text(json.dumps(dict(args=args,launcher_sha256=d.sha(Path(__file__)),
        source_commit=head,probe_pid=os.getpid()),indent=2)+'\n')
    print(json.dumps(dict(probe_pid=os.getpid(),source_commit=head)),flush=True)
    os.execv(args[0],args)


def main():
    if sys.argv[1:] == ['--child']:
        assert os.environ.get('LRMM_T636_ROOT_CHILD') == '1'
        child()
    assert sys.argv[1:] == ['--execute'], 'Explicit --execute required'
    assert not (ROOT/'var/t636-swap-recovery-actual01').exists()
    for port in (18800,34005,33286,33167,33168):
        with socket.socket() as s:
            assert s.connect_ex(('127.0.0.1',port)) != 0, 'A required port is already occupied'
    with tempfile.TemporaryDirectory(prefix='lrmm-t636-') as directory:
        control = str(Path(directory)/'control')
        command = ['ssh','-fNT','-M','-S',control,'-o','BatchMode=yes',
            '-o','StrictHostKeyChecking=yes','-o','ExitOnForwardFailure=yes','-o','ServerAliveInterval=30']
        for local,remote in ((34005,22005),(33286,21286),(33167,20167),(33168,20168)):
            command += ['-L',f'127.0.0.1:{local}:127.0.0.1:{remote}']
        try:
            subprocess.run(command+['mini'],check=True,timeout=30)
            result = subprocess.run([str(ROOT/'.venv/bin/python'),'-B',__file__,'--child'],cwd=ROOT,
                env={**os.environ,'LRMM_T636_ROOT_CHILD':'1'})
            return result.returncode
        finally:
            if Path(control).exists():
                subprocess.run(['ssh','-S',control,'-O','exit','mini'],capture_output=True,timeout=15)


if __name__ == '__main__':
    raise SystemExit(main())
