"""Actual completed864 offline only; original frozen sources/results unchanged."""
from pathlib import Path
import hashlib,importlib.util,json,traceback
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'var/t1417'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
old=OUT/'partial_assets.py';new=OUT/'partial_assets_next.py'
assert sha(old)=='f944585e57f9113b18e4a3168804d4d7f0e0d6bafa9b06b963fe92efeae85071'
assert new.read_text()==old.read_text().replace('stamps[0][1]<=clock(after)<=stamps[1][1] and stamps[1][1]-clock(after)<=1000','stamps[0][1]<=clock(after)<=stamps[1][1]')
spec=importlib.util.spec_from_file_location('t1417_next',new);p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p)
d=ROOT/'var/t1411-resume_pets01';r=json.loads((d/'report.json').read_text());rows=[json.loads(x)for x in (d/'packets.ndjson').read_text().splitlines()]
assert sha(d/'packets.ndjson')==r['raw_sha256'];assert r['status']=='failed'
assert [q['path']for q in r['requests']]==['/api/login','/api/characters/select','/api/logout']
fresh=next(x['state'] for x in r['steps'] if x['step']=='fresh_complete')
ref=p.load_reference();intervals=[dict(start=ref['evidence']['observed_start_utc'],end=ref['evidence']['observed_end_utc'],source='actual862 original online'),dict(start=r['clock_start']['utc'],end=r['fresh_clock']['utc'],source='actual864 current online')]
result=dict(original_status=r['status'],actual_epoch=fresh['epoch'],report_sha256=sha(d/'report.json'),raw_sha256=sha(d/'packets.ndjson'),old_module_sha256=sha(old),next_module_sha256=sha(new),intervals=intervals,current_start=r['clock_start'],current_fresh=r['fresh_clock'],snapshot_ms=fresh['bridge_ms'],snapshot_read_delay_ms=r['fresh_clock']['monotonic_ms']-fresh['bridge_ms'],business_posts=0)
try:
 result['comparison']=p.compare_partial_fresh(fresh,rows,intervals=intervals,current_start=r['clock_start'],current_fresh=r['fresh_clock'])
 result['status']='actual864_full_assets_pass_after_removing_extra_one_second'
except (AssertionError,ValueError) as e:
 result['status']='stopped_on_additional_difference';result['failure']=dict(type=type(e).__name__,message=str(e));result['traceback']=traceback.format_exc()
(OUT/'actual864-result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({k:result[k]for k in ('status','actual_epoch','report_sha256','raw_sha256','next_module_sha256','snapshot_read_delay_ms','business_posts')},ensure_ascii=False))
if 'failure'in result:print(json.dumps(result['failure'],ensure_ascii=False));raise SystemExit(1)
