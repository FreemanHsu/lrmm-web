"""Root frozen multi-ref restoration bundle and non-force task cleanup."""
from pathlib import Path
import datetime,gzip,hashlib,json,os,subprocess,sys
ROOT=Path('/Users/jun/Repos/lrmm-web');OUT=ROOT/'var/t1407';SUMMARY=OUT/'summary.json';BUNDLE=ROOT/'var/milestone-archives/t1407-deliveries.bundle'
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def git(*args,cwd=ROOT):return subprocess.check_output(['git',*args],cwd=cwd,stderr=subprocess.PIPE)
def put(p,v):
 assert not p.exists();p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
def idle(w):
 p=subprocess.run(['lsof','-n','-P','-a','-d','cwd','-F','pn'],capture_output=True,text=True)
 assert p.returncode==0 and not p.stderr and not any(l[1:]==str(w) or l[1:].startswith(str(w)+'/') for l in p.stdout.splitlines() if l.startswith('n'))
def check(t):
 w=Path(t['tree']);ref='refs/heads/'+t['branch'];assert w==Path('/Users/jun/.codex/worktrees')/t['task'].lower()/'lrmm-web'
 assert git('rev-parse','HEAD',cwd=w).decode().strip()==git('rev-parse',ref).decode().strip()==t['head'] and not git('status','--porcelain',cwd=w)
 for c in t['commit_equivalence']:
  old,new=c['delivery_commit'],c['integrated_commit'];assert git('diff',old+'^',old,'--binary','--full-index')==git('diff',new+'^',new,'--binary','--full-index')
  subprocess.run(['git','merge-base','--is-ancestor',new,'HEAD'],cwd=ROOT,check=True)
 data=json.loads((OUT/(t['task'].lower()+'.json')).read_text());artifacts=data['artifacts'];assert data['excluded_python_cache_count']==0
 ignored={p for p in git('ls-files','--others','--ignored','--exclude-standard','-z',cwd=w).decode().split('\0') if p}
 assert ignored=={v['relative_path'] for v in artifacts};checked=[]
 for a in artifacts:
  p=w/a['relative_path'];assert p.is_file() and not p.is_symlink() and sha(p)==a['sha256']
  candidates=[x for x in a['archive_candidates'] if x['matches_original']];assert candidates
  q=Path(candidates[0]['path']);assert q.is_relative_to(ROOT/'docs/evidence') and q.is_file()
  raw=q.read_bytes();raw=gzip.decompress(raw) if candidates[0]['comparison']=='gzip_decompressed' else raw
  # Older inventory names the exact comparison style; suffix determines gzip storage only.
  if hashlib.sha256(raw).hexdigest()!=a['sha256'] and q.suffix=='.gz':raw=gzip.decompress(q.read_bytes())
  assert hashlib.sha256(raw).hexdigest()==a['sha256']
  git('ls-files','--error-unmatch',str(q.relative_to(ROOT)))
  checked.append(dict(relative_path=a['relative_path'],archive=str(q.relative_to(ROOT)),sha256=a['sha256']))
 idle(w);return checked
assert sys.argv[1:] in (['--prepare'],['--remove']);s=json.loads(SUMMARY.read_text());assert len(s['trees'])==3
saved=json.loads((ROOT/'var/t1405-selected-save01.json').read_text());lease=json.loads((ROOT/'var/t1405-selected-save01-lease.json').read_text());assert saved['complete'] and lease['status']=='released' and lease['result_sha256']==sha(ROOT/'var/t1405-selected-save01.json')
if sys.argv[1:] == ['--prepare']:
 records={t['task']:check(t) for t in s['trees']};assert not BUNDLE.exists()
 git('bundle','create',str(BUNDLE),*['refs/heads/'+t['branch'] for t in s['trees']]);git('bundle','verify',str(BUNDLE));heads=git('bundle','list-heads',str(BUNDLE)).decode();digest=sha(BUNDLE)
 attachments=json.loads((OUT/'root-attachments-before.json').read_text())['attachments']
 for t in s['trees']:
  ref='refs/heads/'+t['branch'];assert t['head']+' '+ref in heads
  d=ROOT/'var/milestone-archives'/t['task'].lower();d.mkdir(parents=True,exist_ok=True);p=d/'delivery.bundle';assert not p.exists();os.link(BUNDLE,p)
  attached=[a for a in attachments if a['identityKey']==t['tree']];assert len(attached)==1
  recovery=attached[0]['payload']['recovery']['ref'];resolved=subprocess.run(['git','rev-parse','--verify',recovery],cwd=ROOT,capture_output=True,text=True)
  put(d/'recovery.json',dict(task=t['task'],worktree=t['tree'],branch=ref,original_commit=t['head'],integrated_commits=t['commit_equivalence'],main_head=git('rev-parse','HEAD').decode().strip(),bundle=str(p),shared_bundle=str(BUNDLE),bundle_sha256=digest,bundle_heads=heads,storage='hardlinks to one immutable full-history multi-ref bundle',attachment=attached[0],old_attachment_ref_resolution=resolved.stdout.strip() if resolved.returncode==0 else None,archived_files=records[t['task']]))
 put(OUT/'root-bundles.json',dict(bundle=str(BUNDLE),sha256=digest,bytes=BUNDLE.stat().st_size,heads=heads,tasks=[t['task'] for t in s['trees']],main_head=git('rev-parse','HEAD').decode().strip(),selected_save_sha256=sha(ROOT/'var/t1405-selected-save01.json')))
 print(json.dumps(dict(status='full_recovery_bundle_verified',tasks=3,bytes=BUNDLE.stat().st_size,sha256=digest)))
else:
 bundle=json.loads((OUT/'root-bundles.json').read_text());assert git('rev-parse','HEAD').decode().strip()==bundle['main_head'] and sha(BUNDLE)==bundle['sha256'];git('bundle','verify',str(BUNDLE))
 results=[]
 for t in s['trees']:
  files=check(t);w=Path(t['tree']);d=ROOT/'var/milestone-archives'/t['task'].lower();p=d/'delivery.bundle';assert os.path.samefile(p,BUNDLE)
  for a in files:
   q=w/a['relative_path'];assert sha(q)==a['sha256'];q.unlink()
  git('worktree','remove',str(w));git('update-ref','-d','refs/heads/'+t['branch'],t['head'])
  assert not w.exists() and t['tree']not in git('worktree','list','--porcelain').decode()
  row=dict(task=t['task'],status='nonforce_tree_and_expected_old_branch_removed',archived_unique_files=len(files),bundle=str(p),bundle_sha256=bundle['sha256'],attachment_unlinked=False);put(d/'cleanup.json',row);results.append(row)
 assert sha(BUNDLE)==bundle['sha256'];git('bundle','verify',str(BUNDLE));put(OUT/'root-removal.json',dict(results=results,bundle_unchanged=True,finished_utc=datetime.datetime.now(datetime.timezone.utc).isoformat()))
 print(json.dumps(dict(status='three_stopped_integrated_trees_removed',unique_files_archived=sum(x['archived_unique_files'] for x in results),bundle_unchanged=True)))
