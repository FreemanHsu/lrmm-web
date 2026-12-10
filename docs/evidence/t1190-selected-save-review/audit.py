"""T1190 inspect completed selected-save artifacts; all live functions disabled."""
import sys,json,hashlib,re,ast,importlib.util
from pathlib import Path
from copy import deepcopy
sys.dont_write_bytecode=True
ROOT=Path('/Users/jun/Repos/lrmm-web');OUT=Path(__file__).parent
sys.path[:0]=[str(ROOT/'tools'),str(ROOT/'gateway'),str(ROOT/'tests/browser')]
import check_enchant_result_save as tool
# Explicit prohibition before calling only pure/local expectation and validators.
def forbidden(*a,**kw):raise AssertionError('live function forbidden in T1190')
tool.run_fixed_query=tool.load_credentials=tool.refined_offline=tool.offline=tool.refined_main=tool.main=forbidden
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();read=lambda p:json.loads(Path(p).read_text())
rp=ROOT/'var/t1188-selected-save01.json';r=read(rp);pin=sha(rp);originalp=ROOT/r['report'];original=read(originalp);activep=ROOT/'var/t1188-selected-save01-lease-active.json';leasep=ROOT/'var/t1188-selected-save01-lease.json';afterp=ROOT/'var/t1188-selected-save01-offline-after.json';active=read(activep);lease=read(leasep);offline=read(afterp);checks=[]
def check(n,c):assert c,n;checks.append(n)
query=r['query'];querysha=hashlib.sha256(query.encode()).hexdigest()
check('exact frozen single SELECT 5167bytes41columns',query==tool.REFINED_QUERY and tool.REFINED_ALLOWED_QUERIES==(query,) and len(query.encode())==5167 and len(r['columns'])==41 and r['columns']==tool.REFINED_COLUMNS and querysha==active['query_sha256']=='1dc81ee82f44a9ea72ec4c4d790f4939cfe51fe12c1d36109563f8330d98210a')
check('only selected own8593 876 201 noother table',set(re.findall(r'i\.item_idx=(\d+)',query))=={'8593','876','201'} and set(re.findall(r'FROM ([\w.]+)',query))=={'gamedata.u_item','gamedata.u_hero'} and query.count(';')==1 and query.endswith("WHERE h.id_idx=1 AND h.hero_order=0 AND h.hero_type=0 AND BINARY h.name=BINARY 'arlen1707' LIMIT 2;"))
check('each item subselect sameown binding',query.count('FROM gamedata.u_item i')==query.count('i.id_idx=h.id_idx AND i.hero_order=h.hero_order')==36 and 'SELECT COUNT(*) FROM gamedata.u_hero x WHERE x.id_idx=1 AND x.hero_order=0' in query)
expected,rebuilt,files=tool.refined_expectation(originalp)
check('local actual original raw model tail recheck produces same580evidence',files==r['evidence_sha256'] and len(files)==580 and expected==r['expected']==active['expected'])
check('original failed exactcase preserved',rebuilt['status']==r['source_report_status']=='failed' and rebuilt['failure']==r['original_failure']==dict(type='AssertionError',message='Protected asset list changed') and r['final_step']=='root_failed_current' and not any(s['step']=='refined_before_close' for s in rebuilt['steps']))
final=next(q['state'] for q in rebuilt['steps'] if q['step']=='root_failed_current');pocket=final['world']['inventory']['pocket'];independent=[1,0,0,final['world']['player']['gold'],1]
for item in (8593,876,201):
 found=[q for q in pocket.values() if q['item']==item];assert len(found)==1;row=found[0]
 independent += [1,row['count'],0,row['slot'],row['item'],row['count'],row['option'],row['option_level'],row['duration'],row['synergy'],row['synergy_level'],None if item==201 else 0]
check('independent selected final mapping equals41expected',independent==expected)
check('exact rows one41 trueints positive201 serial',tool.refined_matching_rows(r['rows'],expected) and type(r['rows'][0][-1]) is int and r['rows'][0][-1]==7717507879908483079)
check('selected_named_map exact notrounded',r['selected_new_read']==dict(zip(r['columns'],r['rows'][0])) and r['serial_rule_matches'] is True)
# Exact validator rejects corruption of every fixed scalar, no bool/float/null coercion.
for i in range(41):
 bad=deepcopy(r['rows']);bad[0][i]=0 if i==40 else bad[0][i]+1
 assert not tool.refined_matching_rows(bad,expected),i
for value in (True,1.0,None,'1'):
 bad=deepcopy(r['rows']);bad[0][0]=value;assert not tool.refined_matching_rows(bad,expected)
for bad in ([],r['rows']*2,[r['rows'][0][:-1]],[r['rows'][0]+[1]]):assert not tool.refined_matching_rows(bad,expected)
check('41field corruption plus strict shape type negativeprobes rejected',True)
check('580 evidence hashes all currentmatch',all(sha(ROOT/n)==h for n,h in r['evidence_sha256'].items()))
check('61 execution source hashes currentmatch',len(r['source_sha256'])==61 and all(sha(ROOT/n)==h for n,h in r['source_sha256'].items()))
check('tool originalcommit lease source binding',active['tool_sha256']==sha(ROOT/'tools/check_enchant_result_save.py')==r['source_sha256']['tools/check_enchant_result_save.py'] and r['source_commit']==active['source_commit']==lease['source_commit']=='f5457b354ed736947e3de4c4de1d3c00b2caac6f' and active['evidence_sha256']==r['evidence_sha256'])
check('report raw SHA notmutated',sha(originalp)==r['report_sha256']==files[r['report']] and sha(originalp.with_name('packets.ndjson'))==rebuilt['raw_sha256']==files[str(originalp.with_name('packets.ndjson').relative_to(ROOT))])
audit=read(originalp.with_name('root-audit.json'));check('accepted tail exact reviewed rootproof',r['accepted_tail']==audit['post_recovery_effect_end'] and r['accepted_tail']['entire_world_and_latest_replayed'] is True and r['accepted_tail']['budget_before']==7 and r['accepted_tail']['budget_after']==5)
check('single console no retry nogame lease',active['owner']=='root' and active['status']=='active' and active['character']=='arlen1707' and active['slot']==0 and active['game_actions'] is False and active['maximum_console_sessions']==1 and active['retries']==0)
check('released immutable lease chain',lease['status']=='released' and all(lease[k]==v for k,v in active.items() if k!='status') and lease['console_logged_out'] is True and lease['offline_unchanged'] is True and lease['result_sha256']==pin)
keys=('mode','epoch','entry_generation','retry','phase','ready','connected','world','pending','latest','transport','packet_counts')
check('root fresh after805 same terminal and before all ownershipRX',all(offline[k]==active['before'][k]==original['terminal_state'][k] for k in keys) and offline['epoch']==805 and offline['phase']=='offline' and offline['world'] is None and offline['pending'] is None and offline['latest']==[] and not offline['connected'] and not offline['ready'] and offline['transport']['last_close']==dict(epoch=804,complete=True,roles=['login','manager','zone']))
log=(ROOT/'var/t1188-selected-save01.log').read_text().splitlines();check('one sanitized completionlog consoleexited sourcesstable',len(log)==1 and json.loads(log[0])==dict(complete=True,console_logged_out=True,source_hashes_stable=True,evidence_stable=True,error_type=None) and all(r[k] is True for k in ('read_only','material876','complete','console_logged_out','source_hashes_stable','evidence_stable')))
# Static frozen executor inspection: one allowed call, same original logout implementation; no invocation.
asttree=ast.parse((ROOT/'tools/check_enchant_result_save.py').read_text());main=next(n for n in asttree.body if isinstance(n,ast.FunctionDef) and n.name=='refined_main');calls=[n for n in ast.walk(main) if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id=='run_fixed_query'];check('one fixedquery callsite original executor no retryloop',len(calls)==1 and ast.unparse(calls[0].args[1])=='REFINED_QUERY' and not any(isinstance(n,(ast.For,ast.While)) for n in ast.walk(main)))
check('audit inputs untouched',sha(rp)==pin and sha(originalp)==r['report_sha256'])
result=dict(status='verified_selected41_normal_logout_save_read',checks=checks,result_sha256=pin,query_sha256=querysha,columns=r['columns'],observed=r['selected_new_read'],source_count=61,evidence_count=580,original_report_status='failed',accepted_tail_class=r['accepted_tail']['classification'],offline=dict(epoch=805,last_close=offline['transport']['last_close']),lease_status=lease['status'],limitations=['Only selected GP and8593/876/201 full records/socket/count/serial observed after normal logout.','Positive201 serial is observed original-generation constraint, not comparison to unavailable SQLbefore or global uniqueness.','No global full-save/crash/Windows/vital persistence claim.','Console completion from stored structured result and frozen executor semantics; no live console recheck.','actual_game_server false in query report means no game actions, not synthetic SQL; no new SQL performed by this audit.'])
(OUT/'audit.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps({k:result[k] for k in ('status','result_sha256','query_sha256','source_count','evidence_count','offline','lease_status')},indent=2));print('checks',len(checks))
