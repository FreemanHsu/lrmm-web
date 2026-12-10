"""Local evidence packaging only. No test/live execution; writes only var/t1527."""
from pathlib import Path
import difflib,gzip,hashlib,json
R=Path(__file__).resolve().parents[2];D=R/'var/t1527';A=D/'archive'
def sha(b):return hashlib.sha256(b).hexdigest()
def read(p):return json.loads((R/p).read_text())
dirs=['t1514','t1520','t1521','t1522','t1523','t1524','t1525','t1523-nonunit01','t1524-member-marquee-01','t1524-member-marquee-02','t1524-member-marquee-03','t1032-member-groups-marquee01','t987-member-browser-marquee01']
files=[];excluded=[]
for name in dirs:
 for p in sorted((R/'var'/name).rglob('*')):
  assert not p.is_symlink(),str(p)
  if not p.is_file():continue
  if '__pycache__'in p.parts or p.suffix=='.pyc':excluded.append({'source':str(p.relative_to(R)),'reason':'rebuildable Python cache; not evidence'});continue
  assert not p.name.endswith(('.tar','.tar.gz','.zip')),str(p)
  files.append(p)
for rel in ['web/member-marquee.js','web/member-selection-ui.js','web/world-player.js','web/index.html','scripts/test.sh','.gitignore','tests/js/test_member_marquee.js','tests/js/test_member_selection_ui.js','tests/browser/test_member_marquee_offline.py','tests/browser/test_member_groups_offline.py','tests/browser/test_member_selection_offline.py','docs/tasks/T1517-member-marquee-contract.md','var/t1523-nonunit.sh']:
 p=R/rel
 if p.is_file():files.append(p)
 else:excluded.append({'source':rel,'reason':'not found under this name; historical report source map retained, no replacement invented'})
start=read('var/t1523-nonunit01/start.json');result=read('var/t1523-nonunit01/result.json')
assert result['exit_code']==0 and result['source_hashes_stable']is True and result['head_stable']is True and len(start['source_sha256'])==result['source_count']==1887
assert sha((R/'var/t1523-nonunit01/default.log').read_bytes())==result['log_sha256']
assert 'web/member-marquee.js'not in start['source_sha256']
reports={key:read('var/'+key+'/report.json')for key in ['t1524-member-marquee-01','t1524-member-marquee-02','t1524-member-marquee-03','t1032-member-groups-marquee01','t987-member-browser-marquee01']}
assert reports['t1524-member-marquee-01']['status']=='failed'
for key,r in reports.items():
 if key!='t1524-member-marquee-01':assert r['status']=='passed'
 assert r['actual_game_server']is False and r['actual_browser']is True and r['source_hashes_stable']is True
 assert all(v=='closed'for v in r['cleanup'].values())
current=(R/'web/world-player.js').read_bytes();old=(R/'var/t1523/world-player-before-marquee-contrast.js').read_bytes()
assert sha(old)==read('var/t1525/sources02.json')['web/world-player.js']==reports['t1524-member-marquee-02']['source_sha256']['web/world-player.js']
assert sha(current)==reports['t1524-member-marquee-03']['source_sha256']['web/world-player.js']
# Explicit exact rendering-only replacement, not a new behavioral review.
oldlines=" ctx.save();ctx.lineWidth=1;ctx.strokeStyle='#ffe191';ctx.fillStyle='rgba(255,225,145,.10)';\n ctx.fillRect(r.left,r.top,r.right-r.left,r.bottom-r.top);ctx.strokeRect(r.left,r.top,r.right-r.left,r.bottom-r.top);ctx.restore();"
newlines=" ctx.save();ctx.fillStyle='rgba(255,225,145,.10)';ctx.fillRect(r.left,r.top,r.right-r.left,r.bottom-r.top);\n ctx.lineWidth=4;ctx.strokeStyle='#152629';ctx.strokeRect(r.left,r.top,r.right-r.left,r.bottom-r.top);\n ctx.lineWidth=2;ctx.strokeStyle='#ffe191';ctx.strokeRect(r.left,r.top,r.right-r.left,r.bottom-r.top);ctx.restore();"
assert old.decode().count(oldlines)==1 and old.decode().replace(oldlines,newlines)==current.decode()
diff=''.join(difflib.unified_diff(old.decode().splitlines(True),current.decode().splitlines(True),fromfile='T1525-reviewed-world-player.js',tofile='T1524-browser03-world-player.js'))
(D/'world-render-only.diff').write_text(diff)
marker=sha((R/'web/member-marquee.js').read_bytes());assert marker==reports['t1524-member-marquee-03']['source_sha256']['web/member-marquee.js']
summary={'task':'T1527','packaging_only':True,'live_or_tests_rerun':False,'nonunit':{'exit_code':0,'source_count':1887,'scope':start['scope'],'head':start['head'],'full_import_or_generated_asset_closure_claimed':False,'member_marquee_omitted_from_original_map':True,'log_sha256':result['log_sha256']},'separately_pinned_member_marquee_sha256':marker,'world_versions':{'T1525_reviewed':sha(old),'T1524_browser03_final':sha(current),'difference':'Only fill order and dark4px/light2px outline; original1px outline replaced','T1525_review_claim_extended_to_final':False},'browser':{key:{'status':r['status'],'checks':len(r['checks']),'actual_game_server':r['actual_game_server'],'cleanup':r['cleanup'],'errors':r['errors'],'report_sha256':sha((R/'var'/key/'report.json').read_bytes())}for key,r in reports.items()},'scope_limits':['Synthetic browser authority, not live move proof.','Research includes bounded original windows and source hashes; does not embed original full EXE/resource collections.','Original source maps retained; packaging does not claim every referenced generated cache is archived.','No nested historical tar archives.','Current .gitignore has member-marquee exception; original nonunit map did not include it.']}
(D/'evidence-summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n')
files.extend([D/'world-render-only.diff',D/'evidence-summary.json',D/'README.md',D/'T1527-task-draft.md',Path(__file__)])
rows=[]
for p in sorted(set(files)):
 rel=p.relative_to(R).as_posix();data=p.read_bytes();binary=p.suffix.lower()in('.png','.jpg','.jpeg','.webp','.gif')
 target=A/rel
 if not binary:target=target.with_name(target.name+'.gz');out=gzip.compress(data,compresslevel=9,mtime=0);encoding='gzip'
 else:out=data;encoding='identity'
 target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(out)
 recovered=gzip.decompress(target.read_bytes())if encoding=='gzip'else target.read_bytes();assert recovered==data
 rows.append({'source':rel,'source_bytes':len(data),'source_sha256':sha(data),'target':target.relative_to(D).as_posix(),'encoding':encoding,'stored_bytes':len(out),'stored_sha256':sha(out),'decoded_sha256':sha(recovered)})
assert all(sha((R/v['source']).read_bytes())==v['source_sha256']for v in rows)
manifest={'task':'T1527','original_file_count':len(rows),'original_bytes':sum(v['source_bytes']for v in rows),'stored_bytes':sum(v['stored_bytes']for v in rows),'all_decoded_bytes_verified':True,'nested_tar_count':0,'excluded':excluded,'files':rows}
(D/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({k:v for k,v in manifest.items()if k!='files'},ensure_ascii=False,indent=2))
