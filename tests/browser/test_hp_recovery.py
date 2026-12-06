"""Opt-in REAL SERVER: one 3704, cut owned socket after actual absolute HP.

Requires exclusive main-agent lease; HTTP game session must be offline.
Server may have already consumed the potion. This probe never resends use.
"""
import asyncio
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import urllib.request
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'gateway'))
from standalone import StandaloneBridge
OUT=ROOT/'var/hp-recovery';OUT.mkdir(parents=True,exist_ok=True)
def stable(inv):
    return {kind:{slot:{k:v for k,v in item.items() if k!='duration'} for slot,item in rows.items()} for kind,rows in inv.items()}
class Probe(StandaloneBridge):
    def __init__(self):
        super().__init__();self.log=OUT/'events.ndjson';self.armed=False;self.cut=None;self.use_sends=0
    def trace(self,direction,role,opcode,size):
        if (direction,role,opcode)==('send','zone',0x84):self.use_sends+=1
        super().trace(direction,role,opcode,size)
    async def on_packet(self,body,received):
        await super().on_packet(body,received)
        if self.armed and body[:3]==b'\xbd\x03\x0a':
            self.armed=False
            self.cut={'packet':body.hex(),'epoch':self.epoch,'operation_status':self.world['inventory_operation']['status'],
                      'inventory':copy.deepcopy(self.world['inventory']),'hp':self.world['player']['hp']}
            self.client.zone.writer.transport.abort()
            raise ConnectionResetError('Controlled disconnect after actual HP update, before inventory consumption receipt')
async def wait(predicate):
    async def loop():
        while not predicate():await asyncio.sleep(.05)
    await asyncio.wait_for(loop(),40)
async def main():
    gateway=json.load(urllib.request.urlopen('http://127.0.0.1:18800/api/state',timeout=5))
    assert gateway['phase']=='offline' and not gateway['connected'],'HTTP session is active'
    bridge=Probe();report={'actual_server':True,'real_browser':False,'status':'running','steps':[],
      'commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
      'source_sha256':{name:hashlib.sha256((ROOT/name).read_bytes()).hexdigest() for name in ('gateway/standalone.py','gateway/consumables.py',str(Path(__file__).relative_to(ROOT)))}}
    def record(label):
        w=bridge.world
        report['steps'].append({'step':label,'epoch':bridge.epoch,'phase':bridge.phase,
          'inventory':copy.deepcopy(w['inventory']) if w else None,'hp':w['player']['hp'] if w else None,
          'map':w['map'] if w else None,'cell':w['player']['cell'] if w else None})
    try:
        await bridge.login();await wait(lambda:bridge.ready);record('before')
        before=stable(bridge.world['inventory']);item=copy.deepcopy(bridge.world['inventory']['pocket']['18'])
        assert item['item']==3704 and item['count']>=2 and all(item[k]==0 for k in ('duration','option','option_level','synergy','synergy_level'))
        old_epoch=bridge.epoch;bridge.armed=True
        obj=dict(epoch=old_epoch,request_id='hp-recovery-once',source_slot=18,expected=item)
        await bridge.api_post('/api/inventory/use-hp',obj)
        await wait(lambda:bridge.cut is not None and bridge.ready and bridge.epoch>old_epoch)
        assert bridge.cut['operation_status']=='pending'
        assert bridge.cut['inventory']['pocket']['18']['count']==item['count']
        expected=copy.deepcopy(before);expected['pocket']['18']['count']-=1
        assert stable(bridge.world['inventory'])==expected
        assert bridge.use_sends==1
        report['cut']=bridge.cut;record('recovered_without_replay')
        try:await bridge.api_post('/api/inventory/use-hp',obj)
        except ValueError:report['old_epoch_rejected']=True
        else:raise AssertionError('Old consumption request accepted')
        await bridge.logout();await bridge.login();await wait(lambda:bridge.ready)
        assert stable(bridge.world['inventory'])==expected and bridge.use_sends==1
        record('relogged');report.update(status='passed',consumed=1,use_sends=bridge.use_sends,
            limits=['fault after actual HP packet; not every possible disconnect boundary','3704 only; server-state rejection not induced'])
    except Exception as error:
        report.update(status='failed',error=type(error).__name__+': '+str(error),cut=bridge.cut);record('failure_state');raise
    finally:
        await bridge.logout();record('normal_logout');report['ended_offline']=bridge.phase=='offline'
        for task in list(bridge.tasks):task.cancel()
        await asyncio.gather(*list(bridge.tasks),return_exceptions=True)
        (OUT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
        print(json.dumps({k:report.get(k) for k in ('status','consumed','use_sends','ended_offline')}))
if __name__=='__main__':asyncio.run(main())
