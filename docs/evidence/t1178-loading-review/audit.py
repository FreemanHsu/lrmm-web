"""T1178 completed-artifact audit; no network/main/services or source writes."""
import sys,json,hashlib,collections,subprocess
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path('/Users/jun/Repos/lrmm-web');OUT=Path(__file__).parent
sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
from test_equipment_enchant_live import refined_entry_proof
from refined_attack_assets import asset_observation
from tree_handoff_flow import asset_observation as protected_assets,EXISTING_TIMERS
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
read=lambda p:json.loads(Path(p).read_text())
rp=ROOT/'var/t1176-prepared01/report.json';rawp=rp.parent/'packets.ndjson';r=read(rp);pin=sha(rp);rows=[json.loads(x) for x in rawp.read_text().splitlines()]
ap=ROOT/'var/t1176-acquire01/report.json';a=read(ap);initial=next(x['state'] for x in a['steps'] if x['step']=='refined_fresh');previous=next(x['state'] for x in a['steps'] if x['step']=='refined_before_close');fresh=r['steps'][2]['state'];last=r['steps'][3]['state'];end=r['terminal_state'];checks=[]
def check(n,c):assert c,n;checks.append(n)
check('original bounded failure staysfailed',r['status']=='failed' and r['failure']==dict(type='AssertionError',message='Unknown or unbounded item timer'))
check('27 original RX rows hash',len(rows)==27 and sha(rawp)==r['raw_sha256'])
check('only login select logout three200 and zero receipts',[(x['path'],x['http_status']) for x in r['requests']]==[(p,200) for p in ['/api/login','/api/characters/select','/api/logout']] and r['refined_attack_receipts']==[])
entry=refined_entry_proof(rows,fresh);entry_last=refined_entry_proof(rows,last)
check('complete actual801entry reparse exact',entry==r['refined_fresh_raw'])
check('zero C3 or any economic RX',not any(q['data'][:2] in ('85','be','c4','9c','b0') for q in rows) and {k:v for k,v in fresh['packet_counts'].items() if k.startswith('zone:send:')}=={'zone:send:100':1,'zone:send:105':1})
try:protected_assets(previous,previous,fresh)
except AssertionError as e:check('reproduced old cached anchor failure',str(e)=='Unknown or unbounded item timer')
else:raise AssertionError('Original timer guard no longer reproduces')
correct=asset_observation(initial,previous,fresh,a['refined_attack_receipts']);correct_last=asset_observation(initial,previous,last,a['refined_attack_receipts']);tail=protected_assets(fresh,fresh,last)
check('real early anchor and exact real purchase receipt passes unchangedhelper',correct['receipts']==correct_last['receipts']==['purchase'])
timers=[]
for group,table in fresh['world']['inventory'].items():
 for key,row in table.items():
  if (group,row['item']) not in EXISTING_TIMERS:continue
  first=initial['world']['inventory'][group][key];old=previous['world']['inventory'][group][key]
  timers.append(dict(group=group,slot=key,item=row['item'],initial=first['duration'],cached_final=old['duration'],current=row['duration'],drop=old['duration']-row['duration'],old_elapsed=(fresh['bridge_ms']-previous['bridge_ms'])/1000,correct_elapsed=(fresh['bridge_ms']-initial['bridge_ms'])/1000))
check('nine cachedtimer values stayed same799',len(timers)==9 and all(t['initial']==t['cached_final'] for t in timers))
check('six pocket238 exceed old236point5 but fit242point8; three equipment9',all((t['drop']==238 and t['old_elapsed']+5<t['drop']<=t['correct_elapsed']+5) if t['group']=='pocket' else t['drop']==9 for t in timers))
check('full eightpet raw identical acquisition to801',set(fresh['world']['pets'])=={f'1:{i}' for i in range(8)} and all(previous['world']['pets'][k]['record_hex']==fresh['world']['pets'][k]['record_hex']==last['world']['pets'][k]['record_hex'] for k in fresh['world']['pets']))
check('201 target and876 source unchanged full8fields',fresh['world']['inventory']['pocket']['19']==previous['world']['inventory']['pocket']['19']==last['world']['inventory']['pocket']['19'] and fresh['world']['inventory']['pocket']['15']==previous['world']['inventory']['pocket']['15']==last['world']['inventory']['pocket']['15'])
check('all owner14stats unchanged',previous['world']['player']['stats']==fresh['world']['player']['stats']==last['world']['player']['stats'])
check('normal802close ofattempt801',r['normal_close_verified'] is True and r['ended_offline'] is True and not r['root_action_required'] and not r['errors'] and end['epoch']==802 and end['phase']=='offline' and end['world'] is None and end['pending'] is None and end['latest']==[] and not end['connected'] and not end['ready'] and end['transport']['zone_connections']==0 and end['transport']['last_close']==dict(epoch=801,complete=True,roles=['login','manager','zone']))
check('capture ends before fresh no laterRX through close',max(q['received_ms'] for q in rows)<fresh['bridge_ms'] and fresh['packet_counts']==last['packet_counts']==end['packet_counts'])
auth=r['authentication_boundaries'];check('one801 authentic slot0 selection',len(auth)==1 and auth[0]['context']['epoch']==801 and auth[0]['manager_rejections']==auth[0]['authentication_timeouts']==0 and auth[0]['selection_id']==r['requests'][1]['body']['selection_id'] and r['requests'][1]['body']['slot']==0 and r['requests'][1]['body']['name']=='arlen1707' and [(e['shape'],e['result']) for e in auth[0]['events'] if e['type']=='login_status']==[('valid',1)])
rtp=ROOT/'var/t1176-prepared01-runtime.json';lp=ROOT/'var/t1176-prepared01-lease-active.json';rt=read(rtp);lease=read(lp);dp=ROOT/'var/t1169-deployment01.json';dep=read(dp)
check('runtime lease source binding',sha(rtp)==r['root_runtime_sha256']==lease['runtime_sha256'] and sha(lp)==r['root_lease_sha256'] and rt['driver_source_sha256']==r['source_sha256'] and rt['execution_source_commit']==lease['source_commit']==r['source_commit'] and rt['deployment_sha256']==sha(dp) and rt['source_commit']==dep['source_commit'])
check('reviewed acquisition refs and offline800 continuity',rt['acquisition_reference']['report_sha256']==sha(ap) and rt['acquisition_reference']['audit_sha256']==sha(ap.parent/'root-audit.json') and all(rt['offline_state'][k]==a['terminal_state'][k] for k in ('mode','phase','epoch','retry','world','pending','transport','ready','connected','latest')))
source_mismatches=[n for n,h in r['source_sha256'].items() if sha(ROOT/n)!=h]
check('570 source hashes currently match',len(r['source_sha256'])==570 and not source_mismatches)
check('loaded212 SHA pinned gitcommit',len(dep['source_sha256'])==212 and all(hashlib.sha256(subprocess.check_output(['git','show',dep['source_commit']+':'+n],cwd=ROOT)).hexdigest()==h for n,h in dep['source_sha256'].items()))
check('original report unchanged',sha(rp)==pin)
result=dict(status='verified_zero_business_original_failed_cached_timer_anchor',report_sha256=pin,raw_sha256=sha(rawp),acquisition_report_sha256=sha(ap),checks=checks,timers=timers,complete_entry=entry,failed_entry=entry_last,full_assets_correct_anchor=correct,full_assets_failed_current=correct_last,tail_assets=tail,source_count=570,execution_commit=r['source_commit'],loaded_commit=dep['source_commit'],fresh_anchor=dict(report_path=str(rp.relative_to(ROOT)),report_sha256=pin,raw_path=str(rawp.relative_to(ROOT)),raw_sha256=sha(rawp),step='refined_fresh',epoch=801,entry_generation=fresh['entry_generation'],bridge_ms=fresh['bridge_ms'],map=fresh['world']['map'],cell=fresh['world']['player']['cell'],gold=fresh['world']['player']['gold'],source876=fresh['world']['inventory']['pocket']['15'],target201=fresh['world']['inventory']['pocket']['19'],owner14stats=fresh['world']['player']['stats'],normal_close_epoch=802),limitations=['Original prepared report remains failed; no C3/enchant attempted.','801 fresh is evidenced full timer origin; subsequent fresh must still compare full assets and own offline continuity.','Original helper threshold unchanged; only799 earliest actual timer projection used for comparison.','No SQL/persistence/global vital rollback resolution, no live reread.'])
(OUT/'audit.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps({k:result[k] for k in ('status','report_sha256','raw_sha256','timers','fresh_anchor')},ensure_ascii=False,indent=2));print('checks',len(checks))
