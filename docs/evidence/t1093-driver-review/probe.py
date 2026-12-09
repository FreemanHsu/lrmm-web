import sys,struct,json
from copy import deepcopy
from pathlib import Path
sys.path.insert(0,'/Users/jun/.codex/worktrees/t1090/lrmm-web/tests/unit')
import test_pet_positive_other_live_driver as h
d=h.d
initial,prefix,first,a,before,b,lifecycle=h.prepared()
body=d.positive_intent(before,other_pet=True);stamp=before['bridge_ms']
mp,ack=h.channels(before)
extra=struct.pack('<BBBH',0xbd,0,11,0)
rows=[dict(r,received_ms=stamp+3+i) for i,r in enumerate(h.old.rows(mp,ack,extra,epoch=before['epoch']))]
metadata=dict(epoch=before['epoch'],write_started_ms=stamp+2,expected=dict(mp=before['world']['pets']['0:0']['stats'][11]))
proof=d.positive_proof(before,body,'rid',rows,metadata,other_pet=True)
op=dict(proof['replayed'],epoch=before['epoch'],started_ms=stamp+1,write_started_ms=stamp+2,cooldown_until=stamp+5002)
assert d.positive_verify(op,body,'rid',proof,other_pet=True)=='result_observed'
life=d.preparation_lifecycle(before,prefix+a+b)
for packet in (mp,extra):life.apply(packet,before['epoch'],life.snapshot()['last_sequence']+1)
after=deepcopy(before);after['bridge_ms']=stamp+7
after['world']['pets']=d._rows(life.snapshot()['records']);after['world']['pet_roster_revision']=life.snapshot()['revision']
after['packet_counts']['zone:send:152']=1;after['pet_positive_operation']=op
# Same complete prefix and compare path used before any recall in positive_run.
d.preparation_lifecycle(after,prefix+a+b+rows)
x=h.old.session();d.positive_other_compare(x,before,after,'extra_debit',cast=True)
assert not x.report['positive_asset_observations']['extra_debit']['protected_differences']
print('REPRO extra post-terminal debit accepted:',before['world']['pets']['0:0']['stats'][11],'->',before['world']['pets']['0:0']['stats'][11]-16,'->0; receipt',op['status'],'protected_differences=[]')
death=bytes((0x6e,))+struct.pack('<H',1<<13|before['world']['player']['entity_id'])+bytes((1,88,113,0,0,0,0,0))
death_rows=h.old.rows(death,mp,ack,epoch=before['epoch'])
p=d.positive_proof(before,body,'rid',death_rows,other_pet=True)
print('REPRO 6E target death before MP/99 replay status:',p['replayed']['status'])
assert p['replayed']['status']=='result_observed'
Path('/private/tmp/t1093-driver-review/findings.json').write_text(json.dumps({'extra_debit_receipt':op,'extra_debit_assets':x.report['positive_asset_observations']['extra_debit'],'death_replay':p},indent=2)+'\n')
