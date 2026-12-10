"""Finite local-only checks. All writes are inside var/t1483/check-work."""
from pathlib import Path
import importlib.util
import hashlib
import json
import shutil
import sys
sys.dont_write_bytecode = True
BASE = Path(__file__).resolve().parent
ROOT = BASE.parents[1]
SOURCE = Path('/Users/jun/Documents/lrmm/client-test/猎人mm客户端')
spec = importlib.util.spec_from_file_location('fixed_bgm_candidate', BASE/'candidate/tools/build_map_bgm_assets.py')
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
WORK = BASE/'check-work'
assert not WORK.exists(), 'Fresh test directory required'
WORK.mkdir()
checks = []
def check(name, ok):
    assert ok, name
    checks.append(name)
def reject(name, fn):
    try: fn()
    except ValueError: checks.append(name)
    else: raise AssertionError(name)
original = {n:m.digest((SOURCE/n).read_bytes()) for n in m.PINS}
first=BASE/'build02'
pack=m.build(SOURCE, WORK/'repeat')
check('deterministic exact output', all((first/n).read_bytes()==(WORK/'repeat'/n).read_bytes() for n in m.OUTPUT_NAMES))
check('fixed public schema and mapping', set(pack)=={'profile_id','maps','tracks','original','limits'} and pack['maps']=={'057':101} and pack['original']=={'volume_max':130,'loop_count':999})
check('original mp3 byte copy', (first/'101.mp3').read_bytes()==(SOURCE/'data/bgm/101.mp3').read_bytes())
manifest=json.loads((first/'manifest.json').read_text())
check('manifest outputs and sources', manifest['source_sha256']==original and all(m.digest((first/n).read_bytes())==sha for n,sha in manifest['output_sha256'].items()))
reject('existing isolated directory rejected', lambda:m.build(SOURCE, WORK/'repeat'))
reject('outside output whitelist rejected', lambda:m.checked_output(SOURCE, ROOT/'var/not-t1483'))
reject('task root output rejected', lambda:m.checked_output(SOURCE, BASE))
(WORK/'link').symlink_to(WORK/'repeat', target_is_directory=True)
reject('symlink parent rejected', lambda:m.checked_output(SOURCE, WORK/'link/new'))
# Copy only the three allowed public original resources, never settings.
copy=WORK/'source'
for n in m.PINS:
    (copy/n).parent.mkdir(parents=True, exist_ok=True); shutil.copyfile(SOURCE/n, copy/n)
for i,n in enumerate(m.PINS):
    p=copy/n; good=p.read_bytes(); p.write_bytes(bytes([good[0]^1])+good[1:])
    dest=WORK/('bad-source-'+str(i))
    reject('wrong source sha rejected '+n, lambda:m.build(copy,dest))
    check('wrong source creates no output '+n, not dest.exists())
    p.write_bytes(good)
# Exercise the real cache branch under a private fake repository, not public web.
fake=WORK/'fixture-repo'
for n in m.DEPENDENCY_PINS:
    (fake/n).parent.mkdir(parents=True, exist_ok=True); shutil.copyfile(ROOT/n,fake/n)
m.ROOT=fake
cache=fake/'web/map-bgm'
m.build(SOURCE,cache)
stats={n:(cache/n).stat().st_mtime_ns for n in m.OUTPUT_NAMES}
m.build(SOURCE,cache)
check('cache idempotence including mtimes', stats=={n:(cache/n).stat().st_mtime_ns for n in m.OUTPUT_NAMES})
(cache/'101.mp3').write_bytes(b'broken-cache')
m.build(SOURCE,cache)
check('cache rebuild restores original bytes', (cache/'101.mp3').read_bytes()==(SOURCE/'data/bgm/101.mp3').read_bytes())
(cache/'sentinel').write_text('keep')
reject('unrelated cache file refused', lambda:m.build(SOURCE,cache))
check('unrelated file untouched', (cache/'sentinel').read_text()=='keep')
(cache/'sentinel').unlink()
(cache/'101.mp3').unlink(); (cache/'101.mp3').symlink_to(SOURCE/'data/bgm/101.mp3')
reject('cache output symlink refused', lambda:m.build(SOURCE,cache))
check('original sources unchanged', original=={n:m.digest((SOURCE/n).read_bytes()) for n in m.PINS})
result={'status':'local_checks_passed','count':len(checks),'checks':checks,'synthetic_cache_root':str(fake),'no_playback':True,'source_sha256':original}
(BASE/'checks.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2))
