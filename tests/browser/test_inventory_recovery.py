"""Opt-in REAL SERVER protocol fault check; no browser or synthetic game results.

Only run under the main agent's exclusive lease with the HTTP gateway offline.
Cuts this test's own connection after the first real slot update, then requires
automatic reentry to reconstruct the whole moved stack without resending it.
"""
import asyncio
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import urllib.request

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'gateway'))
from standalone import StandaloneBridge

OUT = ROOT / 'var/inventory-recovery'
OUT.mkdir(parents=True, exist_ok=True)


def stable(inv):
    return {kind: {slot: {k: v for k, v in item.items() if k != 'duration'} for slot, item in rows.items()}
            for kind, rows in inv.items()}


class Probe(StandaloneBridge):
    def __init__(self):
        super().__init__()
        self.log = OUT / 'events.ndjson'
        self.armed = False
        self.cut = None
        self.move_sends = 0

    def trace(self, direction, role, opcode, size):
        if (direction, role, opcode) == ('send', 'zone', 0x83):
            self.move_sends += 1
        super().trace(direction, role, opcode, size)

    async def on_packet(self, body, received):
        await super().on_packet(body, received)
        if self.armed and body[:2] == b'\x85\x12':
            self.armed = False
            self.cut = {'epoch': self.epoch, 'packet': body.hex(),
                        'operation_status': self.world['inventory_operation']['status'],
                        'inventory': copy.deepcopy(self.world['inventory'])}
            self.client.zone.writer.transport.abort()
            # Stop reading even if the second server update is already buffered.
            raise ConnectionResetError('Controlled disconnect after first inventory slot update')


async def wait(predicate):
    async def loop():
        while not predicate():
            await asyncio.sleep(.05)
    await asyncio.wait_for(loop(), 40)


async def main():
    gateway = json.load(urllib.request.urlopen('http://127.0.0.1:18800/api/state', timeout=5))
    assert gateway['phase'] == 'offline' and not gateway['connected'], 'Another owned gateway session is active'
    bridge = Probe()
    report = {'actual_server': True, 'browser': False, 'status': 'running', 'steps': [],
              'commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
              'probe_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}

    def record(label):
        w = bridge.world
        report['steps'].append({'step': label, 'epoch': bridge.epoch, 'phase': bridge.phase,
                                'inventory': copy.deepcopy(w['inventory']) if w else None,
                                'map': w['map'] if w else None, 'cell': w['player']['cell'] if w else None})

    try:
        await bridge.login()
        await wait(lambda: bridge.ready)
        record('before')
        before = stable(bridge.world['inventory'])
        item = copy.deepcopy(bridge.world['inventory']['pocket']['18'])
        assert item['item'] == 3704 and item['duration'] == 0 and '79' not in bridge.world['inventory']['pocket']
        epoch = bridge.epoch
        bridge.armed = True
        request = {'epoch': epoch, 'request_id': 'recovery-outbound', 'source_slot': 18,
                   'target_slot': 79, 'expected': item}
        await bridge.api_post('/api/inventory/move', request)
        await wait(lambda: bridge.cut is not None and bridge.ready and bridge.epoch > epoch)
        assert bridge.cut['operation_status'] == 'pending'
        report['cut'] = bridge.cut
        record('recovered_after_one_slot_confirmation')
        inv = bridge.world['inventory']
        assert '18' not in inv['pocket'] and inv['pocket']['79']['item'] == item['item']
        assert inv['pocket']['79']['count'] == item['count']
        expected = copy.deepcopy(before)
        expected['pocket']['79'] = {**expected['pocket'].pop('18'), 'slot': 79}
        assert stable(inv) == expected
        assert bridge.move_sends == 1, 'Uncertain economic intent must not be resent'
        try:
            await bridge.api_post('/api/inventory/move', request)
        except ValueError:
            report['old_epoch_rejected'] = True
        else:
            raise AssertionError('Old request was accepted')
        await bridge.api_post('/api/inventory/move', {'epoch': bridge.epoch, 'request_id': 'recovery-restore',
                               'source_slot': 79, 'target_slot': 18, 'expected': copy.deepcopy(inv['pocket']['79'])})
        await wait(lambda: bridge.world['inventory_operation']['status'] == 'confirmed')
        assert stable(bridge.world['inventory']) == before
        assert bridge.move_sends == 2
        record('restored_original_inventory')
        await bridge.logout()
        await bridge.login()
        await wait(lambda: bridge.ready)
        assert stable(bridge.world['inventory']) == before
        record('relogged_original_inventory')
        await bridge.logout()
        record('normal_logout')
        report.update(status='passed', ended_offline=True, total_move_sends=bridge.move_sends,
                      limits=['fault triggered after actual first 0x85; no server-rule changes',
                              'full-stack to empty slot only; swap/split/merge not covered'])
    except Exception as error:
        report.update(status='failed', error=type(error).__name__ + ': ' + str(error), cut=bridge.cut)
        record('failure_state')
        raise
    finally:
        await bridge.logout()
        for task in list(bridge.tasks):
            task.cancel()
        await asyncio.gather(*list(bridge.tasks), return_exceptions=True)
        (OUT / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
        print(json.dumps({'status': report['status'], 'moves_sent': bridge.move_sends, 'cut_occurred': bridge.cut is not None}))


if __name__ == '__main__':
    asyncio.run(main())
