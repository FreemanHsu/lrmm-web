#!/usr/bin/env python3
"""Read-only milestone audit; writes only its requested JSON report.

No remove, prune, clean, checkout, branch mutation, network, process control,
configuration-content read or symlink traversal. Candidates are conditional on
root's inactive-task attestation and a final recheck before any separate cleanup.
"""
import argparse
from collections import Counter, defaultdict
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_BASE = '60693f5b7ae298b5ba7170d01f8ecdd17bde1dce'
PROTECTED_BRANCHES = {'main', 'codex/1707-complete-client'}
ENV = dict(os.environ, GIT_OPTIONAL_LOCKS='0', GIT_TERMINAL_PROMPT='0')
EVIDENCE = {
 'T005': ('docs/tasks/T005-inventory-move.md','协议模块5ce4fa7审查后集成为faead63'),
 'T007': ('docs/tasks/T007-avatar-build.md','子任务5580038已审查并集成e188c9b'),
 'T009': ('docs/PROGRESS.md','T009解码器f6cf60b'),
 'T012': ('docs/PROGRESS.md','T009解码器f6cf60b'),
 'T013': ('docs/PROGRESS.md','T009解码器f6cf60b'),
 'T017': ('docs/PROGRESS.md','通用NPC子范围 · dbbbf37实服'),
 'T018': ('docs/PROGRESS.md','通用NPC子范围 · dbbbf37实服'),
 'T275': ('docs/PROGRESS.md','T275的0..3开放装备槽'),
 'T278': ('docs/PROGRESS.md','T275的0..3开放装备槽'),
 'T282': ('docs/PROGRESS.md','T282正常收回UI已主审集成'),
 'T286': ('docs/PROGRESS.md','T286固定四源marked地图对象'),
 'T290': ('docs/PROGRESS.md','T286固定四源marked地图对象'),
 'T297': ('docs/PROGRESS.md','T297显式ob138投影已root审集成'),
 'T307': ('docs/PROGRESS.md','T307已主审集成为33efd2a'),
 'T314': ('docs/tasks/T314-passive-reentry-fresh-recovery.md','root已逐行审查driver'),
 'T321': ('docs/PROGRESS.md','T321纯区域引擎已集成569c3ee'),
 'T322': ('docs/PROGRESS.md','T322可选176区域元数据已集成714887f'),
 'T323': ('docs/PROGRESS.md','T323已集成82bff80'),
 'T324': ('docs/PROGRESS.md','T324已集成c291836'),
 'T325': ('docs/tasks/T325-region-integration-review.md','主库集成2a566bc'),
 'T327': ('docs/tasks/T327-registered-regions-review.md','集成d5666af；root审读'),
 'T328': ('docs/PROGRESS.md','四图区域/NPC当前投影已接正常导航'),
 'T329': ('docs/PROGRESS.md','四图区域/NPC当前投影已接正常导航'),
 'T331': ('docs/PROGRESS.md','T331验收工具快审已修CSS坐标'),
 'T332': ('docs/PROGRESS.md','T332布局集成26806ce、T333独审通过'),
 'T333': ('docs/PROGRESS.md','T332布局集成26806ce、T333独审通过'),
 'T335': ('docs/PROGRESS.md','T338-02原数学实际成功'),
 'T336': ('docs/PROGRESS.md','T336纯确认集成86d8f65'),
 'T338': ('docs/PROGRESS.md','T338-02原数学实际成功'),
 'T339': ('docs/PROGRESS.md','T339/T340正常复活预览'),
 'T340': ('docs/PROGRESS.md','T339/T340正常复活预览'),
}


def git(*args, cwd=ROOT, binary=False):
    raw = subprocess.check_output(['git','--no-optional-locks','-C',str(cwd),*args],env=ENV)
    return raw if binary else raw.decode('utf-8','surrogateescape')


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def file_sha(path):
    # No symlink traversal; also detect a file replacement during the read.
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    try:
        before = os.fstat(fd)
        if not stat.S_ISREG(before.st_mode):
            raise ValueError('Artifact is not a regular file')
        h = hashlib.sha256()
        while chunk := os.read(fd, 1024*1024):
            h.update(chunk)
        after = os.fstat(fd)
        if (before.st_size,before.st_mtime_ns,before.st_ino) != (after.st_size,after.st_mtime_ns,after.st_ino):
            raise ValueError('Artifact changed while hashing')
        return h.hexdigest()
    finally:
        os.close(fd)


def worktrees():
    raw = git('worktree','list','--porcelain','-z')
    rows, row = [], {}
    for field in raw.split('\0'):
        if not field:
            if row:
                rows.append(row); row = {}
            continue
        key, _, value = field.partition(' ')
        row[key] = value or True
    if row: rows.append(row)
    return rows


def stable_ids(revision, single=False):
    args = ['git','--no-optional-locks','-C',str(ROOT)]
    args += (['show','--format=commit %H'] if single else ['log','--no-merges','--format=commit %H'])
    args += ['--no-ext-diff','--no-renames','--patch',revision,'--']
    producer = subprocess.Popen(args,stdout=subprocess.PIPE,env=ENV)
    try:
        result = subprocess.run(['git','patch-id','--stable'],stdin=producer.stdout,
                                stdout=subprocess.PIPE,check=True,env=ENV)
        producer.stdout.close()
        if producer.wait() != 0: raise ValueError('Git patch producer failed')
    finally:
        if producer.poll() is None:
            producer.stdout.close();producer.wait()
    return [line.split() for line in result.stdout.decode().splitlines()]


def status(path):
    fields = git('status','--porcelain=v1','-z','--untracked-files=all','--ignored=matching',cwd=path).split('\0')
    rows=[]; index=0
    while index<len(fields):
        value=fields[index];index+=1
        if not value:continue
        row={'status':value[:2], 'path':value[3:]}
        if 'R' in value[:2] or 'C' in value[:2]:
            row['original_path']=fields[index];index+=1
        rows.append(row)
    return rows


def sensitive(relative):
    parts=relative.parts
    for part in parts:
        lower=part.lower()
        if (lower in ('.venv','venv','.aws','.ssh','.codex','.agents','.env','config.json')
                or lower.startswith(('credential','secret','config.'))
                or lower.endswith(('.pem','.key'))):return True
    return False


def inventory(path,baseline):
    tracked=set(filter(None,git('ls-files','-z',cwd=path).split('\0')))
    ignored=set(filter(None,git('ls-files','--others','--ignored','--exclude-standard','-z',cwd=path).split('\0')))
    top=defaultdict(lambda:defaultdict(lambda:{'files':0,'bytes':0}))
    artifacts=[];protected=[];symlinks=[];untracked=[];ignored_other=[];pycache=[];examples=[]
    for folder,dirs,names in os.walk(path,followlinks=False):
        dirs.sort();names.sort()
        for name in dirs[:]:
            node=Path(folder)/name;relative=node.relative_to(path)
            if name=='.git':dirs.remove(name);continue
            if node.is_symlink():
                symlinks.append(relative.as_posix());dirs.remove(name)
            elif sensitive(relative):
                protected.append({'path':relative.as_posix(),'kind':'directory','contents_not_read':True})
                dirs.remove(name)
        for name in names:
            node=Path(folder)/name;relative=node.relative_to(path);rel=relative.as_posix()
            if rel=='.git':continue
            info=node.lstat()
            category='tracked' if rel in tracked else 'ignored' if rel in ignored else 'untracked'
            group=top[relative.parts[0]][category];group['files']+=1;group['bytes']+=info.st_size
            if stat.S_ISLNK(info.st_mode):symlinks.append(rel);continue
            if rel=='config.example.json' and category=='tracked':
                # Compare Git object identities only: do not read configuration
                # contents. The unchanged tracked template remains in main Git.
                old=git('rev-parse','HEAD:'+rel,cwd=path).strip()
                integrated=git('rev-parse',baseline+':'+rel).strip()
                if old==integrated:
                    examples.append(dict(path=rel,git_blob=old,preserved_in_main_git=True,contents_not_read=True))
                    continue
            if not stat.S_ISREG(info.st_mode) or sensitive(relative):
                protected.append({'path':rel,'kind':'file','bytes':info.st_size,'contents_not_read':True});continue
            if category=='untracked':untracked.append(rel)
            if relative.parts[0]=='var':
                artifacts.append({'path':rel,'bytes':info.st_size,'sha256':file_sha(node),'git_class':category})
            elif category=='ignored':
                (pycache if '__pycache__' in relative.parts or node.suffix=='.pyc' else ignored_other).append(rel)
    return dict(top_level={k:dict(v) for k,v in sorted(top.items())},var_artifacts=artifacts,
                var_files=len(artifacts),var_bytes=sum(r['bytes'] for r in artifacts),
                protected=protected,symlinks=symlinks,untracked_files=untracked,
                other_ignored=ignored_other,regenerable_pycache_files=len(pycache),tracked_config_examples=examples)


def acceptance(task, base):
    if task not in EVIDENCE:return None
    path, phrase=EVIDENCE[task]
    raw=git('show',base+':'+path,binary=True)
    lines=raw.decode().splitlines()
    matching=[dict(line=i,text=line) for i,line in enumerate(lines,1) if phrase in line]
    if not matching:return None
    task_docs=git('ls-tree','-r','--name-only',base,'--','docs/tasks/').splitlines()
    return dict(commit=base,path=path,sha256=sha(raw),matches=matching,
                task_records=[name for name in task_docs if Path(name).name.startswith(task+'-')],
                note='Later root integration/acceptance record overrides historical delivery-only wording; scope is the task, not entire D09.')


def blob(commit,path):return git('show',commit+':'+path,binary=True)


def manual_equivalence(commit,base):
    """Two reviewed fixed cases; unknown '+' commits remain protected."""
    if commit.startswith('67f208ac'):
        integrated=git('rev-parse','3e25802^{commit}').strip()
        names=git('diff-tree','--no-commit-id','--name-only','-r',commit).splitlines()
        expected={'docs/tasks/T290-pet-pocket-move-ui.md','tests/browser/test_pet_pocket_move_offline.py',
                  'tests/js/pet_pocket_move_rows.json','tests/js/test_pet_pocket_move_ui.js','web/index.html','web/pet-ui.js'}
        if set(names)!=expected:return None
        proof=[]
        for name in names:
            old,new=blob(commit,name),blob(integrated,name)
            if name=='web/index.html':
                extra=b'map-object-renderer.js"></script><script src="'
                if new.count(extra)!=1 or new.replace(extra,b'',1)!=old:return None
                mode='identical_after_removing_one_preexisting_map_object_renderer_script_from_integrated_html'
            else:
                if old!=new:return None
                mode='identical_blob'
            proof.append(dict(path=name,branch_sha256=sha(old),integrated_sha256=sha(new),comparison=mode))
        result=dict(kind='reviewed_manual_integration',integrated_commit=integrated,files=proof,
                    residual_artifacts=[],note='Only HTML difference is the separate map-object-renderer script retained by root.')
    elif commit.startswith('f6334a8e'):
        integrated=git('rev-parse','ccb2f2c^{commit}').strip()
        names=git('diff-tree','--no-commit-id','--name-only','-r',commit).splitlines()
        code=['tests/browser/test_pet_pocket_swap_reentry_live.py','tests/unit/test_pet_pocket_swap_reentry_driver.py']
        document='docs/tasks/T314-passive-reentry-fresh-recovery.md'
        artifacts=['var/t314/delivery-sha256.json','var/t314/frozen-bridge-verification.json',
                   'var/t314/offline-unit-01.log','var/t314/offline-unit-02.log']
        if set(names)!=set(code+[document]+artifacts):return None
        proof=[]
        for name in code+[document]:
            old,new=blob(commit,name),blob(integrated,name)
            if (name in code and old!=new) or (name==document and not new.startswith(old)):return None
            proof.append(dict(path=name,branch_sha256=sha(old),integrated_sha256=sha(new),
                              comparison='identical_blob' if name in code else 'original_document_is_exact_prefix_plus_root_acceptance'))
        result=dict(kind='reviewed_manual_integration',integrated_commit=integrated,files=proof,
                    residual_artifacts=[dict(path=name,sha256=sha(blob(commit,name))) for name in artifacts],
                    note='Root intentionally omitted four tracked var artifacts from main Git; archive them before deleting this unique task ref.')
    else:return None
    if subprocess.run(['git','merge-base','--is-ancestor',integrated,base],cwd=ROOT,env=ENV).returncode:
        return None
    return result


def audit(base,attested):
    baseline=git('rev-parse',base+'^{commit}').strip()
    current=git('rev-parse','HEAD').strip()
    trunk_ids=defaultdict(list)
    for patch,commit in stable_ids(baseline):trunk_ids[patch].append(commit)
    initial=worktrees();rows=[]
    for listed in initial:
        path=Path(listed['worktree']);branch=str(listed.get('branch','')).removeprefix('refs/heads/')
        row=dict(path=str(path),branch=branch,head=listed['HEAD'])
        if path==ROOT or branch in PROTECTED_BRANCHES:
            row.update(classification='retain',reasons=['Main/current integration checkout is protected.'])
            rows.append(row);continue
        match=re.fullmatch(r'codex/(t[0-9]{3})-[a-z0-9-]+',branch)
        reasons=[]
        if not match:reasons.append('Not an explicit codex/tXXX task branch.')
        if not attested:reasons.append('No root attestation that old task agents are inactive.')
        if listed.get('locked') or listed.get('prunable'):reasons.append('Locked or prunable worktree needs separate review.')
        if path.is_symlink() or any(parent.is_symlink() for parent in path.parents):
            row.update(classification='retain',reasons=['Worktree path includes a symlink; not traversed.'])
            rows.append(row);continue
        row['git_root']=git('rev-parse','--show-toplevel',cwd=path).strip()
        row['git_dir']=git('rev-parse','--absolute-git-dir',cwd=path).strip()
        row['actual_branch']=git('symbolic-ref','--short','HEAD',cwd=path).strip()
        row['actual_head']=git('rev-parse','HEAD',cwd=path).strip()
        if (row['git_root']!=str(path) or row['actual_branch']!=branch or row['actual_head']!=row['head']):
            reasons.append('Worktree registration and actual identity differ.')
        row['status']=status(path)
        if any(r['status']!='!!' for r in row['status']):reasons.append('Uncommitted or untracked changes exist.')
        row['inventory']=inventory(path,baseline)
        if any(row['inventory'][key] for key in ('protected','symlinks','untracked_files','other_ignored')):
            reasons.append('Protected/config/venv/external link or unclassified local output must be preserved.')
        task=match.group(1).upper() if match else None
        row['task']=task;row['acceptance']=acceptance(task,baseline)
        if not row['acceptance']:reasons.append('No pinned root task acceptance/integration record.')
        unique=[]
        for line in git('cherry',baseline,row['head']).splitlines():
            mark,commit=line.split();item=dict(commit=commit,cherry=mark,
                subject=git('show','-s','--format=%s',commit).strip())
            ids=stable_ids(commit,single=True)
            patch=ids[0][0] if len(ids)==1 else None
            item['stable_patch_id']=patch;item['equivalent_main_commits']=trunk_ids.get(patch,[])
            if mark=='-' and item['equivalent_main_commits']:
                item['proof']='stable_patch_id_and_git_cherry'
            else:
                manual=manual_equivalence(commit,baseline)
                if manual:item['manual_integration']=manual
                else:reasons.append('Unique commit lacks complete equivalence: '+commit)
            unique.append(item)
        row['unique_commits']=unique
        residual=[a for u in unique for a in u.get('manual_integration',{}).get('residual_artifacts',[])]
        observed={a['path']:a['sha256'] for a in row['inventory']['var_artifacts']}
        if any(observed.get(a['path'])!=a['sha256'] for a in residual):
            reasons.append('Manual-integration residual artifact differs or is missing.')
        if status(path)!=row['status'] or git('rev-parse','HEAD',cwd=path).strip()!=row['head']:
            reasons.append('Worktree changed during audit.')
        if reasons:classification='retain'
        elif row['inventory']['var_files']:classification='candidate_after_private_archive'
        else:classification='candidate_no_artifact_archive'
        row.update(classification=classification,reasons=reasons or ['Task accepted; all unique source/doc changes integrated; no unsaved work.'])
        if row['inventory']['var_files']:
            row['archive_recommendation']=dict(source=str(path/'var'),
                destination=str(ROOT/'var'/'milestone-archives'/'t353'/path.parent.name/'var'),
                files=row['inventory']['var_files'],bytes=row['inventory']['var_bytes'],
                required='Root copies entire var privately without following symlinks, then verifies every listed size/SHA before removing worktree or branch.')
        rows.append(row)
    branches=[]
    candidates={r['branch']:r['classification'] for r in rows if r['classification'].startswith('candidate')}
    for line in git('for-each-ref','--format=%(refname:short) %(objectname)','refs/heads').splitlines():
        name,head=line.split();branches.append(dict(branch=name,head=head,
            disposition=candidates.get(name,'retain'),reason='Candidate only after associated worktree conditions' if name in candidates else 'Protected main/current, active, user, or unaudited branch'))
    final=worktrees()
    old_initial=[r for r in initial if Path(r['worktree'])!=ROOT]
    old_final=[r for r in final if Path(r['worktree'])!=ROOT]
    if old_initial!=old_final:raise ValueError('Task worktree registrations changed during audit')
    return dict(schema=1,tool='T358',read_only=True,generated_utc=datetime.now(timezone.utc).isoformat(),
        repository=str(ROOT),integration_baseline=baseline,main_head_at_start=current,
        main_head_at_end=git('rev-parse','HEAD').strip(),inactive_tasks_root_attested=attested,
        worktrees=rows,branches=branches,summary=dict(Counter(r['classification'] for r in rows)),
        artifact_totals=dict(files=sum(r.get('inventory',{}).get('var_files',0) for r in rows),
                             bytes=sum(r.get('inventory',{}).get('var_bytes',0) for r in rows)),
        protections=['No deletion/move/prune/clean/checkout/branch mutation was performed.',
          'main and codex/1707-complete-client stay; active/user/unknown tasks stay.',
          'No config/credential contents read; metadata only; no symlink followed.',
          'Only var regular artifact bytes were SHA-hashed, never printed or decoded.',
          'Root must recheck original HEAD/status, verify required private archive, remove worktree/branch, then detach app attachment separately.',
          'Do not delete app recovery/archive refs. Historical partial task acceptance does not assert whole-product completion.'])


def main():
    parser=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    parser.add_argument('--base',default=DEFAULT_BASE)
    parser.add_argument('--inactive-task-worktrees-attested',action='store_true')
    parser.add_argument('--output',default='var/t358-worktree-audit.json')
    args=parser.parse_args()
    output=ROOT/args.output
    if output.parent!=ROOT/'var' or output.is_symlink() or any(p.is_symlink() for p in output.parents):
        raise ValueError('Report must be a regular direct main var path')
    report=audit(args.base,args.inactive_task_worktrees_attested)
    output.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(dict(report=str(output),summary=report['summary'],artifacts=report['artifact_totals']),ensure_ascii=False))


if __name__=='__main__':main()
