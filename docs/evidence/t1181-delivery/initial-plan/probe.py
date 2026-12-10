"""T1181 finite read-only proposal probe; never imports/executes tool main."""
from copy import deepcopy
from pathlib import Path
import hashlib,json,struct,sys
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[2];MAIN=Path('/Users/jun/Repos/lrmm-web')
sys.path[:0]=[str(ROOT/'gateway'),str(ROOT/'tests/browser')]
from skill_effects import skill_effects,reset_skill_effect_state,apply_skill_effect_snapshot,reduce_skill_effects
from refined_attack_assets import asset_observation,equal
from test_equipment_enchant_live import refined_enchant_proof,refined_entry_proof,writes
p=MAIN/'var/t1176-prepared02/report.json';rawp=p.with_name('packets.ndjson');data=p.read_bytes();raw=rawp.read_bytes();r=json.loads(data);rows=[json.loads(x)for x in raw.splitlines()if x.strip()]
def one(label):
 values=[x['state']for x in r['steps']if x['step']==label];assert len(values)==1;return values[0]
fresh=one('refined_fresh');recovered=one('refined_recovered');final=one('root_failed_current');records=r['refined_attack_receipts'];receipt=records[0]
body=next(x['body']for x in r['requests']if x['path']=='/api/inventory/enchant')
proof=refined_enchant_proof(receipt['before'],receipt['after'],body,rows)
entry=refined_entry_proof(rows,recovered)
assert equal(proof,r['refined_enchant_proof'])
pre=[x['state']for x in r['steps']if x['step']=='refined_before_resync'];assert len(pre)==2 and equal(pre[0],pre[1])
original_error=None
try:asset_observation(fresh,recovered,final,records)
except AssertionError as e:original_error=str(e)
assert original_error=='Protected asset list changed'
checked=0
for x in r['steps']+r['root_write_preimages']:
 s=x['state']
 if s.get('phase')=='online' and s.get('ready')is True and fresh['bridge_ms']<=s['bridge_ms']<=recovered['bridge_ms']:
  asset_observation(fresh,s,recovered,records);checked+=1
suffix=[(i,row)for i,row in enumerate(rows)if row['received_ms']>recovered['bridge_ms']]
assert len(suffix)==2 and all(row['epoch']==recovered['epoch']==final['epoch'] and row['received_ms']<=final['bridge_ms']for _,row in suffix)
assert suffix[0][1]['received_ms']<=suffix[1][1]['received_ms']
assert [bytes.fromhex(row['data'])[0]for _,row in suffix]==[0x45,0xbc]
def tail_check(tail):
 event=skill_effects(bytes.fromhex(tail[0]['data']))
 assert equal(event,dict(kind=3,entity=recovered['world']['player']['entity_id'],action=1,effects=[dict(skill=29,effect=14)]))
 source=recovered['world']['player']['effects'];assert equal(source,[dict(kind=29,slot=14)])
 state=apply_skill_effect_snapshot(reset_skill_effect_state(recovered['epoch'],event['entity']),bytes((1,29,14)),epoch=recovered['epoch'],entity=event['entity'])
 assert equal(state.public(),recovered['world']['skill_effects'])
 result=reduce_skill_effects(state,event,epoch=recovered['epoch'])
 assert equal(result.public(),final['world']['skill_effects']) and equal(final['world']['player']['effects'],[])
 packet=bytes.fromhex(tail[1]['data']);assert len(packet)==33 and packet[:2]==b'\xbc\x03'
 stats=list(struct.unpack_from('<14H',packet,2));free=int.from_bytes(packet[30:32],'little');budget=packet[32]
 for s in (recovered,final):
  pl=s['world']['player'];assert equal(pl['stats'],stats) and equal(pl['free_points'],free) and pl['hp']==stats[10] and pl['max_hp']==stats[12]
 assert recovered['world']['player']['budget']==7 and final['world']['player']['budget']==budget==5
 expected_latest=deepcopy(recovered['latest']);assert len(expected_latest)==1;expected_latest[0]['budget']=budget
 assert equal(expected_latest,final['latest']) and equal(recovered['transport'],final['transport']) and writes(recovered)==writes(final)
 normalized=deepcopy(final);normalized['world']['player']['effects']=deepcopy(source)
 observation=asset_observation(fresh,recovered,normalized,records)
 # For this actual sample even every world field outside the three decoded
 # effect/budget projections is identical; no generic exemption is proposed.
 compared=deepcopy(final['world']);compared['player']['effects']=deepcopy(source);compared['player']['budget']=7;compared['skill_effects']=deepcopy(state.public())
 assert equal(compared,recovered['world'])
 return event,observation
actual_tail=[x[1]for x in suffix];event,observation=tail_check(actual_tail)
rejected=[]
for name,datahex in [('other_owner','4503170001011d0e'),('start','4503160000011d0e'),('other_slot','4503160001011d0d'),('other_skill','4503160001011c0e')]:
 changed=deepcopy(actual_tail);changed[0]['data']=datahex
 try:tail_check(changed)
 except AssertionError:rejected.append(name)
 else:raise AssertionError(name)
assert len(rejected)==4 and p.read_bytes()==data and rawp.read_bytes()==raw
out=dict(status='read_only_proposal_probe_passed',original_status=r['status'],original_failure=r['failure'],report_sha256=hashlib.sha256(data).hexdigest(),raw_sha256=hashlib.sha256(raw).hexdigest(),prefix_snapshots_checked=checked,real_enchant_model_verified=True,recovered_original_entry_pets=entry['pets67'],resync_label_duplicate_count=2,resync_states_strict_equal=True,tail_original_rows=[dict(raw_line_index=i,row=row)for i,row in suffix],effect_delta=event,budget_before=7,budget_after=5,other_world_fields_identical=True,normalized_full_asset_observation=observation,rejected_counterexamples=rejected,proposal_only=True,sql_executed=False)
(ROOT/'var/t1181/probe-result.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps({k:v for k,v in out.items()if k not in ('tail_original_rows','normalized_full_asset_observation')},ensure_ascii=False))
