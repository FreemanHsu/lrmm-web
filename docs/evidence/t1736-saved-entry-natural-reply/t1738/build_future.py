from pathlib import Path
import hashlib,json
D=Path('var/t1738');s=(D/'saved948_entry.py').read_text();head=s[:s.index('def load_reference():')];tail=s[s.index('def compare_fresh('):]
head=head.replace("/'pins948.json'","/'pins.json'").replace("CASE='var/t1730-growth01'","CASE='var/t1736-growth01'").replace("AUDIT='var/t1730/root-audit.json'","AUDIT='var/t1736/root-audit.json'").replace("LEASE='var/t1730-lease01.json'","LEASE='var/t1736-lease01.json'").replace('var/t1738/saved948_entry.py','var/t1738/reentry_assets.py').replace('var/t1738/pins948.json','var/t1738/pins.json')
head=head.replace("active['stats'][10:14]==[75,17,196,60]","active['stats'][10:14]==[77,19,196,60]").replace('Fixed actual948 active208 Lv21 HP75/MP17/XP82869','Fixed actual950 active208 Lv21 HP77/MP19/XP82869')
head=head.replace('Fixed observed actual948 -> fresh023 active208. No auth/sender; strict75/17; unresolved settlement retained.','Fixed accepted observation950 -> future active208. Strict saved77/19; original948 unresolved settlement retained.')
tail=tail.replace('>949','>951').replace('released949','released951').replace('prior_epoch=948','prior_epoch=950')
load='''def load_reference():
 """Unavailable until root950 acceptance/release are explicitly pinned."""
 for path,h in PINS.items():require(file_sha(path)==h,'Fixed950 source/evidence changed: '+path)
 require(AUDIT in PINS and LEASE in PINS,'Root950 acceptance and released951 pins required; disabled')
 r=fixed(CASE+'/report.json');a=fixed(AUDIT);l=fixed(LEASE);ind=fixed('var/t1738/audit.json')
 require(r['status']=='failed' and a['original_status']=='failed' and r['failure']['message']=='Fixed actual948 active208 Lv21 HP75/MP17/XP82869','Original timing false rejection retained')
 require(a['status']=='root_actual950_zero_business_entry_verified' and ind['status']=='independent_actual950_zero_business_entry_verified' and a['full_assets_verified']is True and ind['full_assets_verified']is True,'Explicit root and independent observed950 acceptance')
 require(a['source_count']==len(r['source_sha256'])==633 and a['report_sha256']==l['report_sha256']==PINS[CASE+'/report.json'] and a['raw_sha256']==l['raw_sha256']==r['raw_sha256']==PINS[CASE+'/packets.ndjson'] and a['source_archive_sha256']==PINS[CASE+'/execution-sources.tar.gz'],'Exact actual950 report/raw/archive')
 require(l['status']=='released' and l['offline_epoch']==951 and l['normal_close_verified']is True and l['root_audit_sha256']==PINS[AUDIT] and l['slot']==2,'Root normalclose950/released951')
 require(all(PINS.get(p)==h and p not in r['source_sha256']for p,h in r['opaque_evidence_sha256'].items()),'All eight opaque external archives pinned')
 import importlib.util
 sp=importlib.util.spec_from_file_location('_t1738_saved948_inspector',ROOT/'var/t1738/saved948_entry.py');old=importlib.util.module_from_spec(sp);sp.loader.exec_module(old)
 rows=[json.loads(v)for v in fixed_bytes(CASE+'/packets.ndjson').splitlines()if v.strip()]
 last=one_state(r,'root_failed_current_candidate_unvalidated')
 observed=old.compare_fresh(last,rows,current_start=r['clock_start'],current_fresh=r['clock_end'])
 require(observed['prior_epoch']==948 and observed['fresh_epoch']==950 and observed['full_assets_verified']is True,'Old saved75/17 proof separate from current77/19')
 require(len(rows)==30 and [q['path']for q in r['requests']]==['/api/login','/api/characters/select','/api/logout'] and all(q['http_status']==200 for q in r['requests']),'Only actual zero-business entry')
 w=last['world'];p=w['pets']['0:0'];require(p['stats'][10:14]==[77,19,196,60] and p['level']==21 and p['experience']=='82869' and p['budget']==0,'Actual950 full current endpoint77/19')
 origin=origin_bytes(p);expected=bytearray(origin);expected[82:84]=(77).to_bytes(2,'little');expected[84:86]=(19).to_bytes(2,'little')
 require(equal(PetView.from_packet(b'\\x67'+expected).public()['view'],view(p)),'Next expected bytes decode to exact actual950 current view')
 tail=[q for q in rows if q['received_ms']>last['bridge_ms']];require(not tail,'Actual950 empty captured tail')
 t=r['terminal_state'];require(t['epoch']==951 and t['phase']=='offline' and t['world']is None and not t['latest'] and t['pending']is None and equal(t['transport']['last_close'],dict(epoch=950,complete=True,roles=['login','manager','zone'])) and r['normal_close_verified']is True,'Actual normalclose950')
 mapping=dict(classification='fixed950_original_saved75_17_then_actualBD77_19_next_expected67',source_generation=p['generation'],resource=208,level=21,active_slot=0,origin_hex=origin.hex(),expected_hex=bytes(expected).hex(),offsets=[i for i in range(120)if origin[i]!=expected[i]],raw_updates=observed['initial_natural_pet_updates'],budget=dict(before=0,expected_new67=0,offset=61),received_new67=False,persistence_verified=False)
 return dict(state=last,rows=rows,tail=[],prior_combat=deepcopy(w['combat']),prior_pet_operation=deepcopy(w['pet_operation']),online_interval={'start':r['clock_start']['utc'],'end':r['clock_end']['utc']},offline_epoch=951,source_sha256=deepcopy(PINS),active_origin_mapping=mapping,original_run_status='failed',second948_settlement_accepted=False,authorization_granted=False,persistence_verified=False)

'''
(D/'reentry_assets.py').write_text(head+load+tail)
pins=json.loads((D/'pins948.json').read_text());r=json.loads(Path('var/t1736-growth01/report.json').read_text());pins.update(r['opaque_evidence_sha256'])
paths=['var/t1736-growth01/'+n for n in ('report.json','packets.ndjson','execution-sources.tar.gz')]+['var/t1738/'+n for n in ('saved948_entry.py','pins948.json','audit.json')]
paths+=['var/t1736/'+n for n in ('root-audit.json',)]+['var/t1736-lease01.json']
for p in paths:
 if Path(p).exists():pins[p]=hashlib.sha256(Path(p).read_bytes()).hexdigest()
(D/'pins.json').write_text(json.dumps(pins,indent=2)+'\n')
