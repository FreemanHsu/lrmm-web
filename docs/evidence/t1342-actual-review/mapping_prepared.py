"""T1342 finite fresh mapping and original journal bounds; no root wrapper import."""
import sys
sys.dont_write_bytecode=True
from pathlib import Path
from copy import deepcopy
import hashlib,importlib.util,json
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'var/t1342'
sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
from test_equipment_enchant_live import refined_selection,writes
from synergy_upgrade_assets import _bd
from refined_attack_assets import equal
from test_self_effect_family_live import EXISTING_TIMERS
spec=importlib.util.spec_from_file_location('t1342_pure_cross',ROOT/'var/t1201_cross_entry.py');cross=importlib.util.module_from_spec(spec);spec.loader.exec_module(cross)
read=lambda p:json.loads(p.read_text())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def one(r,name):
 a=[q['state']for q in r['steps']if q['step']==name];assert len(a)==1;return a[0]
def floor(r,a,path,last,new):
 assert sha(path)==r['raw_sha256'];rows=[json.loads(s)for s in path.read_text().splitlines()];tail=[q for q in rows if q['received_ms']>last['bridge_ms']];player=deepcopy(last['world']['player'])
 for q in tail:
  assert q['epoch']==last['epoch']and q['received_ms']<=r['terminal_state']['bridge_ms'];_bd(player,bytes.fromhex(q['data']))
 assert a['close_tail']==dict(raw=tail,derived_player_after_raw=player,actual_snapshot_after_tail_available=False)
 assert all(player['stats'][i]<=new['world']['player']['stats'][i]<=new['world']['player']['stats'][i+2]for i in(10,11))
 return dict(hp=player['stats'][10],mp=player['stats'][11])
outputs={};pins={}
for phase in ('prepared',):
 r=read(ROOT/f'var/t1337-{phase}01/report.json');fresh=one(r,'refined_fresh')
 if phase=='acquire':
  oldpath=ROOT/'var/t1318-prepared01';old=read(oldpath/'report.json');audit=read(oldpath/'root-audit.json');last=one(old,'refined_before_close');entry=one(old,'refined_recovered');label='refined_recovery_raw';source='audited880_prepared_with_recovery';saved=r['predecessor_fresh_mapping']
 else:
  oldpath=ROOT/'var/t1337-acquire01';old=read(oldpath/'report.json');audit=read(oldpath/'root-audit.json');last=one(old,'refined_before_close');entry=one(old,'refined_fresh');label='refined_fresh_raw';source='audited881_acquire01';saved=r['acquisition_fresh_mapping']
 raw=oldpath/'packets.ndjson';anchor=cross.raw_anchor(old,raw,entry,label)
 clock_end=dict(utc=saved['duration_budget']['intervals'][-1]['end'],monotonic_ms=r['clock_start']['monotonic_ms']+saved['duration_budget']['monotonic_seconds']*1000)
 compared=cross.compare_fresh(last,entry,fresh,anchor_68_received_ms=anchor,historical_intervals=[dict(start=old['observed_start_utc'],end=old['observed_end_utc'],source=source)],current_start=r['clock_start'],current_fresh=clock_end)
 tail=floor(old,audit,raw,last,fresh)
 if phase=='acquire':
  for n,h in saved['reference_sha256'].items():assert sha(ROOT/n)==h;pins[n]=h
  compared.update(reference_sha256=saved['reference_sha256'],selected_sql_verified_separately=True,wire_serial_verified=False,last_complete_snapshot='refined_before_close',actual_tail_vital_floor=tail,actual_complete_snapshot_after_tail=False)
 else:
  assert audit['movement_raw_verified']is True and audit['saved_endpoint']==last['world']['player']['cell']==last['latest'][0]['cell']==last['latest'][0]['target']
  compared.update(source_raw_sha256=old['raw_sha256'],actual_purchase_mapping=refined_selection(fresh,profile_id='refined-wisdom-stone-881-v1'),saved_endpoint=audit['saved_endpoint'],old_cached_player_cell=last['world']['player']['cell'],position_normalization='comparison copy uses separately audited authoritative66/75 endpoint',actual_tail_vital_floor=tail,actual_complete_snapshot_after_tail=False)
 assert equal(compared,saved),(phase,'mapping differs')
 # Bound the original SSE journal read by the saved byte offset and final snapshot clock.
 wanted={'shop_operation','inventory_operation','inventory_delta','gold','vitals','phase','protocol','login_status','transport_close','transport_closed','character_selection'}
 selected=[];digest=hashlib.sha256();start=r['authentication_journal_offset'];end=start
 with (ROOT/'var/standalone-events.ndjson').open('rb')as f:
  f.seek(start)
  while line:=f.readline():
   q=json.loads(line)
   if q.get('bridge_ms',0)>r['terminal_state']['bridge_ms']:break
   digest.update(line);end=f.tell()
   if q.get('type')in wanted:selected.append(q)
 assert selected==read(OUT/f'{phase}-events.json') and selected[-1]['id']==r['terminal_state']['last_event_id']
 assert selected[-1]['bridge_ms']<=r['terminal_state']['bridge_ms']
 states=[q['state']for q in r['steps']+r['root_write_preimages']+r['refined_asset_observations']if q['state'].get('world')and q['state']['ready']]
 for s in states:
  counts=writes(s);assert counts['zone:send:100']==counts['zone:send:105']==1
  if phase=='acquire':
   assert set(counts)<={'zone:send:100','zone:send:105','zone:send:155','zone:send:157'}
   assert counts.get('zone:send:155',0)<=4 and counts.get('zone:send:157',0)<=2
  else:
   assert set(counts)<={'zone:send:100','zone:send:105','zone:send:195'}and counts.get('zone:send:195',0)<=1
   if s['epoch']!=fresh['epoch']:assert counts=={'zone:send:100':1,'zone:send:105':1}
 rows=[json.loads(x)for x in (ROOT/f'var/t1337-{phase}01/packets.ndjson').read_text().splitlines()]
 times=[dict(epoch=q['epoch'],received_ms=q['received_ms'])for q in rows if bytes.fromhex(q['data'])[0]==0x68]
 outputs[phase]=dict(mapping=compared,journal=dict(path='var/standalone-events.ndjson',start=start,end=end,sha256_of_bounded_original_bytes=digest.hexdigest(),selected_events=len(selected),last_id=selected[-1]['id']),original68_times=times,strict_send_budget_all_complete_snapshots=True)
 for n in (oldpath/'report.json',oldpath/'root-audit.json',raw):pins[str(n.relative_to(ROOT))]=sha(n)
 if phase=='prepared':assert len(times)==2;outputs[phase]['original68_gap_seconds']=(times[1]['received_ms']-times[0]['received_ms'])/1000
pins['var/t1201_cross_entry.py']=sha(ROOT/'var/t1201_cross_entry.py')
(OUT/'prepared-mapping-and-bounds.json').write_text(json.dumps(dict(status='passed',phases=outputs,input_sha256=pins),ensure_ascii=False,indent=2)+'\n')
print('Prepared actual fresh mapping, tail floors, journal byte ranges and all snapshot send budgets verified')
