import sys,json,gzip,hashlib
from pathlib import Path
ROOT=Path('/Users/jun/Repos/lrmm-web');sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
from test_map113_live import assets,protected,digest
from entry import map_entry
out=ROOT/'var/t1015-slot2-observe01';r=json.loads((out/'report.json').read_text())
old=json.loads(gzip.decompress((ROOT/'docs/evidence/t944-map014-actual02/report.json.gz').read_bytes()))
assert r['status']=='observed_normal_entry_and_close' and all(r[k] for k in ('normal_close_verified','ended_offline','source_hashes_stable','zero_business_intents')) and not r['errors'] and not r.get('cleanup_error')
assert [q['path'] for q in r['requests']]==['/api/login','/api/characters/select','/api/logout']
assert hashlib.sha256((out/'packets.ndjson').read_bytes()).hexdigest()==r['raw_sha256']
prior=next(x['state'] for x in old['steps'] if x['step']=='final_assets');fresh=next(x['state'] for x in r['steps'] if x['step']=='fresh_entry');final=next(x['state'] for x in r['steps'] if x['step']=='final_assets')
for s in (fresh,final):
 assert s['epoch']==664 and s['world']['map']=='023' and s['world']['player']['cell']==[166,39]
 assert assets(prior['world'])==assets(s['world'])
 assert s['pending'] is None and s['world']['combat']['target'] is None
 assert set(s['world']['pets'])=={f'1:{i}' for i in range(6)}
 for k,p in s['world']['pets'].items():assert p['origin']['record_hex']==prior['world']['pets'][k]['origin']['record_hex']
rows=[json.loads(l) for l in (out/'packets.ndjson').read_text().splitlines()];packets=[bytes.fromhex(v['data']) for v in rows if v['epoch']==664]
b66=[b for b in packets if b[0]==0x66];assert len(b66)==1
entry=map_entry(b66[0],2);assert entry['player']['experience']=='23100' and entry['player']['level']==15 and entry['map']=='023'
for p in fresh['world']['pets'].values():assert packets.count(b'\x67'+bytes.fromhex(p['origin']['record_hex']))==1
assert r['terminal_state']['phase']=='offline' and r['terminal_state']['epoch']==665 and r['terminal_state']['world'] is None and r['terminal_state']['transport']['zone_connections']==0
proof=dict(status='verified_slot2_growth_baseline',report_sha256=hashlib.sha256((out/'report.json').read_bytes()).hexdigest(),source_commit=r['source_commit'],baseline_step='final_assets',baseline_state_sha256=digest(final),full_other_assets_verified=True,all6_original_pocket67_byte_equal=True,raw66_verified=True,root_review='root-review.json',historical_comparator='docs/evidence/t944-map014-actual02/report.json.gz',historical_comparator_sha256=hashlib.sha256((ROOT/'docs/evidence/t944-map014-actual02/report.json.gz').read_bytes()).hexdigest(),scope='Zero-business fresh664 and final_assets exactly equal protected historical562; no actions or growth yet')
(out/'growth-baseline-proof.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n')
print('Fresh664/final complete assets exact historical562; original66 and six67 verified; strict growth proof saved')
