"""T1177 completed-artifact read-only audit. No live entrypoints."""
import sys,json,hashlib,subprocess,collections
from pathlib import Path
from copy import deepcopy
sys.dont_write_bytecode=True
ROOT=Path('/Users/jun/Repos/lrmm-web');OUT=Path(__file__).parent
sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
from test_equipment_enchant_live import refined_entry_proof,reviewed_quote,one_command
from refined_attack_assets import asset_observation
from tree_handoff_flow import asset_observation as protected_assets
from gameplay import inventory_delta
from shop import shop_catalog
from shop_purchase import OrdinaryPurchase
from shop_purchase_profile import ordinary_purchase_profile
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
read=lambda p:json.loads(Path(p).read_text())
rp=ROOT/'var/t1176-acquire01/report.json';rawp=rp.parent/'packets.ndjson';r=read(rp);pin=sha(rp)
rows=[json.loads(line) for line in rawp.read_text().splitlines()];checks=[]
def check(name,condition):assert condition,name;checks.append(name)
check('31 capture rows and raw SHA',len(rows)==31 and sha(rawp)==r['raw_sha256'])
check('exact eight200POST and zero other business',[ (q['path'],q['http_status']) for q in r['requests']]==[(p,200) for p in ['/api/login','/api/characters/select','/api/shop/open','/api/shop/close','/api/shop/open','/api/shop/buy','/api/shop/close','/api/logout']])
check('real observed acquisition status only',r['status']=='observed_refined_acquire_requires_root_review' and r['actual_game_server'] is True and r['synthetic_events'] is False)
steps={q['step']:q['state'] for q in r['steps']};fresh=steps['refined_fresh'];before=steps['before_buy_201'];after=steps['buy_result_201'];final=steps['refined_before_close'];end=r['terminal_state'];record=r['refined_attack_receipts'][0];op=record['receipt'];body=r['requests'][5]['body']
entry=refined_entry_proof(rows,fresh);check('independent complete66/8x67/68/43/44/4A/46 proof',entry==r['refined_fresh_raw'])
check('exact one purchase bound complete snapshots',len(r['refined_attack_receipts'])==1 and record['kind']=='purchase' and record['before']==before and record['after']==after and op==after['world']['shop_operation'] and op['request_id']==body['request_id'])
catalogs=[q for q in rows if q['data'].startswith('9c')];parsed=[shop_catalog(bytes.fromhex(q['data'])) for q in catalogs]
check('two complete raw9C equal',len(catalogs)==2 and parsed[0]==parsed[1])
for i,label in enumerate(('initial_quote_201','purchase_catalog_201')):
 c=steps[label]['shop_session']['catalog'];check('catalog full '+label,parsed[i]=={k:c[k] for k in ('npc','mode','tax_ratio','items')} and r['refined_catalog_proofs'][i]==[catalogs[i]])
c=before['shop_session']['catalog'];quote,row=reviewed_quote(c,201)
check('body exact current NPC33/catalog3/201 quantity1 quote2500',body==dict(epoch=799,npc_key='5:8',expected_resource=33,revision=c['revision'],slot=row['slot'],expected=quote,request_id=op['request_id']) and quote['total']==2500 and c['tax_ratio']==100)
first=next(i for i in range(80) if str(i) not in before['world']['inventory']['pocket']);check('first empty19 ordinary source shape',first==19 and op['slot']==first)
raw85=[q for q in rows if q['data'].startswith('85')];rawbe=[q for q in rows if q['data'].startswith('be')]
check('one85 then oneBE strictly inside purchase interval',len(raw85)==len(rawbe)==1 and before['bridge_ms']<raw85[0]['received_ms']<rawbe[0]['received_ms']<=after['bridge_ms'])
slot,item=inventory_delta(bytes.fromhex(raw85[0]['data']));gold=int.from_bytes(bytes.fromhex(rawbe[0]['data'])[1:],'little')
check('actual eightfield201 slot19 and GP2500',slot==19 and item==dict(slot=19,item=201,count=1,option=0,option_level=0,duration=0,synergy=0,synergy_level=0) and gold==4169082335 and before['world']['player']['gold']-gold==2500)
pocket=deepcopy(before['world']['inventory']['pocket']);model=OrdinaryPurchase(op['request_id'],pocket,before['world']['player']['gold'],0,profile=ordinary_purchase_profile(201),quantity=1,unit_price=2500)
stages=[model.public()];pocket[str(slot)]=item;model.observe_inventory(pocket,slot,1);stages.append(model.public());model.observe_gold(gold,2);stages.append(model.public())
expected=model.public();expected.update(epoch=799,npc_key='5:8',npc_resource=33,catalog_revision=c['revision'],catalog_slot=row['slot'])
check('actual parsed85 BE replay model full public equal',stages[1]['status']=='pending' and stages[-1]['status']=='confirmed' and expected==op)
check('raw proofs full equal',r['raw_proofs']['buy_201']=={'goldBE':rawbe,'slot85_19':raw85})
one_command(before,after,157);check('one actual send157 counter no optimistic85-only confirmation',True)
asset=asset_observation(fresh,before,after,[record]);endassets=asset_observation(fresh,after,final,[record]);tail=protected_assets(after,after,final)
preimages=[]
for q in r['root_write_preimages']:
 s=q['state'];receipts=[record] if s['bridge_ms']>=after['bridge_ms'] else []
 preimages.append({'stage':q['stage'],'proof':asset_observation(fresh,fresh,s,receipts)})
check('all10 actual arm dispatch full snapshots accepted',len(preimages)==10)
check('eight complete pet raw unchanged throughout sameentry',set(fresh['world']['pets'])=={f'1:{i}' for i in range(8)} and all(s['world']['pets']==fresh['world']['pets'] for s in (before,after,final)))
priorr=read(ROOT/'var/t1170-acquire01/report.json');prior=next(q['state'] for q in priorr['steps'] if q['step']=='root_failed_current');mapping=protected_assets(prior,prior,fresh)
check('real797 to799 full fresh mapping equals root',mapping==r['return_prefix_fresh_mapping']['evidence'] and r['return_prefix_fresh_mapping']['reference']=={'report_sha256':sha(ROOT/'var/t1170-acquire01/report.json'),'audit_sha256':sha(ROOT/'var/t1170-acquire01/root-return-prefix-audit.json')})
check('all8 crossentry original120B exact',all(prior['world']['pets'][k]['record_hex']==fresh['world']['pets'][k]['record_hex'] for k in fresh['world']['pets']))
for key in ('stats','experience','free_points','level'):
 check('owner unchanged '+key, fresh['world']['player'][key]==final['world']['player'][key])
check('876ten and scroll93 untouched',final['world']['inventory']['pocket']['15']==fresh['world']['inventory']['pocket']['15'] and final['world']['inventory']['pocket']['15']['count']==10 and final['world']['inventory']['pocket']['1']==fresh['world']['inventory']['pocket']['1'] and final['world']['inventory']['pocket']['1']['count']==93)
check('cancel has zero game sends',steps['buy_201_cancel']['packet_counts']==steps['refined_cancelled']['packet_counts'])
check('final shop closed no pending',final['shop_session']['catalog'] is None and not final['shop_session']['pending'] and not final['shop_session']['uncertain'] and final['pending'] is None)
check('normal800 complete799 close',r['normal_close_verified'] is True and r['ended_offline'] is True and not r['root_action_required'] and not r['errors'] and end['epoch']==800 and end['retry']==0 and end['phase']=='offline' and not end['connected'] and not end['ready'] and end['world'] is None and end['pending'] is None and end['latest']==[] and end['transport']['zone_connections']==0 and end['transport']['last_close']==dict(epoch=799,complete=True,roles=['login','manager','zone']))
check('no capturedRX after actualBE and no late RX counter at close',rows[-1]==rawbe[0] and max(q['received_ms'] for q in rows)<final['bridge_ms'] and {k:v for k,v in final['packet_counts'].items() if ':receive:' in k}=={k:v for k,v in end['packet_counts'].items() if ':receive:' in k})
auth=r['authentication_boundaries'];check('one correct slot0 initial auth',len(auth)==1 and auth[0]['context']['epoch']==799 and auth[0]['selection_id']==r['requests'][1]['body']['selection_id'] and r['requests'][1]['body']['name']=='arlen1707' and r['requests'][1]['body']['slot']==0 and auth[0]['manager_rejections']==auth[0]['authentication_timeouts']==0 and [(e['shape'],e['result']) for e in auth[0]['events'] if e['type']=='login_status']==[('valid',1)])
runtimep=ROOT/'var/t1176-acquire01-runtime.json';leasep=ROOT/'var/t1176-acquire01-lease-active.json';runtime=read(runtimep);lease=read(leasep);deployp=ROOT/'var/t1169-deployment01.json';deploy=read(deployp)
check('lease runtime loaded/execution binding',sha(runtimep)==r['root_runtime_sha256']==lease['runtime_sha256'] and sha(leasep)==r['root_lease_sha256'] and runtime['driver_source_sha256']==r['source_sha256'] and lease['source_commit']==runtime['execution_source_commit']==r['source_commit'] and runtime['deployment_sha256']==sha(deployp) and runtime['source_commit']==deploy['source_commit']=='0e735bebb7d0582b368fb73e17f9586eed5b03f7')
check('offline798 source continuity',all(runtime['offline_state'][k]==priorr['terminal_state'][k] for k in ('mode','phase','epoch','retry','world','pending','transport','ready','connected','latest')))
check('all570 execution source hashes independently stable at audit',len(r['source_sha256'])==570 and all(sha(ROOT/n)==h for n,h in r['source_sha256'].items()))
check('loaded212 backend git object hashes',len(deploy['source_sha256'])==212 and all(hashlib.sha256(subprocess.check_output(['git','show',deploy['source_commit']+':'+n],cwd=ROOT)).hexdigest()==h for n,h in deploy['source_sha256'].items()))
unresolved=[]
def walk(v,p=''):
 if isinstance(v,dict):
  if v.get('prior_session') is True:return
  if v.get('status') in ('pending','unconfirmed','conflict'):unresolved.append(p)
  for k,x in v.items():walk(x,p+'/'+k)
 elif isinstance(v,list):
  for i,x in enumerate(v):walk(x,p+'/'+str(i))
walk(final);check('no current unresolved terminal economic operation',not unresolved)
check('original report unchanged',sha(rp)==pin)
result=dict(status='verified_unique201_purchase_normalclose',checks=checks,report_sha256=pin,raw_sha256=sha(rawp),raw_counts=dict(collections.Counter(q['data'][:2] for q in rows)),complete_entry=entry,catalogs=parsed,actual85=raw85,actualBE=rawbe,model_replay=stages,model_full_receipt=expected,replay_sequence_is_derived_not_actual_RX=True,assets=asset,final_assets=endassets,tail_assets=tail,fresh_mapping=mapping,preimages=preimages,source_count=570,execution_commit=r['source_commit'],loaded_commit=deploy['source_commit'],prepared_before=dict(epoch=799,map=final['world']['map'],cell=final['world']['player']['cell'],gold=final['world']['player']['gold'],target201=final['world']['inventory']['pocket']['19'],source876=final['world']['inventory']['pocket']['15'],owner14stats=final['world']['player']['stats'],skill_points=final['world']['skill_points'],quests=final['world']['quests']),limitations=['Only acquisition accepted; no876 application yet.','Capture has no outbound9D raw: actual HTTP plus send157 counter;85 is RX, not command ACK identity.','Model replay seq1/2 derived relative ordering only, not original RX sequence.','No selectedSQL/durable persistence/global vital rollback resolution.','Auth/close based on archived trusted state and approved metadata, not live revisit.'])
(OUT/'audit.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps({k:result[k] for k in ('status','report_sha256','raw_sha256','raw_counts','source_count','prepared_before')},ensure_ascii=False,indent=2));print('checks',len(checks))
