"""AST/pure extracted probes only. No future report, wrapper import or main call."""
from pathlib import Path
from copy import deepcopy
import ast,hashlib,json,math,tarfile,io
R=Path(__file__).resolve().parents[2];D=R/'var/t1511';source=(D/'audit.py').read_text();tree=ast.parse(source);compile(tree,'candidate','exec')
checks=[]
functions={n.name:n for n in tree.body if isinstance(n,ast.FunctionDef)}
mp3=next(ast.literal_eval(n.value)for n in tree.body if isinstance(n,ast.Assign)and any(isinstance(t,ast.Name)and t.id=='MP3_SHA'for t in n.targets))
ns={'deepcopy':deepcopy,'json':json,'math':math,'MP3_SHA':mp3,'tarfile':tarfile,'Path':Path,'hashlib':hashlib}
selected=[functions[n]for n in ('require','equal','finite','audit_music','verify_archive')]
exec(compile(ast.Module(body=selected,type_ignores=[]),'pure_extracted','exec'),ns)
manifest=json.loads((R/'web/map-bgm/manifest.json').read_text());filehash=hashlib.sha256((R/'web/map-bgm/101.mp3').read_bytes()).hexdigest()
fresh={'epoch':12345,'entry_generation':6,'world':{'map':'057'}}
observation=dict(mode='playing',currentTime=.75,duration=80.0,paused=False,readyState=4,src='map-bgm/101.mp3',loop=False,playbackRate=1,epoch=12345,entry_generation=6,generation=9)
record=dict(status='actual_current_entry_playback_observed',original_sha256=mp3,observation=observation,full_track_or_windows_verified=False)
run=lambda v,**kw:ns['audit_music'](v,fresh,file_sha256=kw.get('file_sha256',filehash),manifest=manifest)
assert run(record)['status']=='actual_current_entry_playback_observed';checks.append('pure synthetic current057 playback with actual local original media/manifest hash accepted')
notverified=dict(status='not_verified',error_type='TimeoutError',full_track_or_windows_verified=False)
r=run(notverified);assert r['status']=='not_verified'and r['reported']==notverified and r['cast_result_affected']is False
checks.append('original not_verified preserved; never upgraded or treated as cast failure')
for key,value in [('epoch',12344),('entry_generation',5),('generation',True),('duration',float('nan')),('currentTime',float('inf')),('currentTime',.1),('loop',True),('playbackRate',2),('src','https://invalid.example/audio.mp3')]:
 v=deepcopy(record);v['observation'][key]=value;r=run(v)
 assert r['status']=='not_verified'and r['reason']=='observed_music_evidence_rejected'and r['cast_result_affected']is False
checks.append('nine wrong media epoch/entry/type/time/loop/rate/URL cases reject music claim only')
assert run(record,file_sha256='0'*64)['status']=='not_verified';checks.append('wrong original file hash rejects music claim')
# Small explicit synthetic archives exercise the exact existing member gate.
path=D/'synthetic-archive.tar.gz';data=b'explicitly synthetic offline archive fixture\n';expected={'safe.py':hashlib.sha256(data).hexdigest()}
with tarfile.open(path,'w:gz')as tf:
 info=tarfile.TarInfo('safe.py');info.size=len(data);tf.addfile(info,io.BytesIO(data))
assert ns['verify_archive'](path,expected)==1
try:ns['verify_archive'](path,{'safe.py':'0'*64})
except AssertionError:pass
else:raise AssertionError('Bad member hash accepted')
try:ns['verify_archive'](path,dict(expected,missing='0'*64))
except AssertionError:pass
else:raise AssertionError('Missing member accepted')
checks.append('synthetic archive exact member/hash accepted; wrong hash and missing source rejected')
main=functions['main'];body=ast.get_source_segment(source,main)
assert body.index('verify_archive(')<body.index("m=load('t1511_reviewed_T1509'")
assert body.index("for p,h in r['source_sha256'].items()")<body.index("m=load('t1511_reviewed_T1509'")
assert 'm.attest('not in body and 'm.base.loading.local('in body
assert 'source_hash256'not in source and 'historical_fresh'not in source and 'var/t1436/'not in source
checks.append('AST source/tar validated before wrapper import; post-close loading.local, no startup attest/866 bridge')
for attr,count in [('owner_pet_positive_proof',2),('OwnerPetPositiveAssets',1)]:
 calls=[n for n in ast.walk(main)if isinstance(n,ast.Call)and isinstance(n.func,ast.Attribute)and n.func.attr==attr]
 assert len(calls)==count
 for call in calls:assert {k.arg:ast.literal_eval(k.value)for k in call.keywords if k.arg in('skill','level')}=={'skill':7,'level':5}
assert 'helper.bridge_fresh(reference,fresh,rows'in body and 'reference=m.predecessor()'in body
assert 'map057_bgm=music'in body and 'retained_owner_mp_gap=reference'in body
checks.append('AST real885 bridge, explicit7/5 two public proofs/assets and old MP debt; music independent result')
# The only call to main is guarded; no candidate module or wrapper imported here.
assert isinstance(tree.body[-1],ast.If) and ast.unparse(tree.body[-1].test)=="__name__ == '__main__'"
assert "['--audit-root-actual']"in body
assert body.index('Sources/evidence changed before release')<body.index("m.put(m.cfg.released,released)")
checks.append('AST explicit root entry and fresh offline/source/evidence gates precede release')
result=dict(status='bounded_pure_candidate_checks_passed',checks=checks,count=len(checks),synthetic_media_probes=True,
            synthetic_archive_probes=True,current_actual_report_read=False,wrapper_imported=False,main_or_attest_executed=False,live_or_save_verified=False)
(D/'checks.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
