from pathlib import Path
import hashlib,importlib.util,json,sys,unittest,ast,difflib
sys.dont_write_bytecode=True
R=Path.cwd();B=R/'var/t1491';C=B/'candidate'
sys.path[:0]=[str(R/'tests/assets'),str(C/'tools')]
# _paths prepends production tools; candidate module is explicitly pinned/loaded first.
p=C/'tools/build_map_bgm_assets.py'
assert p.read_bytes()==(R/'var/t1483/candidate/tools/build_map_bgm_assets.py').read_bytes()
s=importlib.util.spec_from_file_location('build_map_bgm_assets',p);m=importlib.util.module_from_spec(s);sys.modules[s.name]=m;s.loader.exec_module(m)
s=importlib.util.spec_from_file_location('test_map_bgm_assets',C/'tests/assets/test_map_bgm_assets.py');t=importlib.util.module_from_spec(s);s.loader.exec_module(t)
t.ROOT=R;t.TEST_BASE=B/'work';t.PREVIEW=C/'tools/build_preview.py';t.MANIFEST=C/'assets-manifest.json'
r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromModule(t));assert r.wasSuccessful()
old=json.loads((B/'old279-cache-before.json').read_text());manifest=json.loads(t.MANIFEST.read_text())['files'];assert len(manifest)==282
assert {n:manifest[n] for n in old}==old
assert all({'bytes':(R/'web'/n).stat().st_size,'sha256':hashlib.sha256((R/'web'/n).read_bytes()).hexdigest()}==v for n,v in old.items())
for n in ('tools/build_preview.py','tests/assets/test_stun_assets.py','assets-manifest.json'):
 assert (R/n).read_bytes()==(B/'before'/n).read_bytes(),n
# New preview AST has exactly one additional import/call pair; remove to compare full old AST.
a=ast.parse(t.PREVIEW.read_text());a.body[-1].body=[n for n in a.body[-1].body if not(isinstance(n,ast.ImportFrom) and n.module=='build_map_bgm_assets') and not(isinstance(n,ast.Expr) and isinstance(n.value,ast.Call) and isinstance(n.value.func,ast.Name) and n.value.func.id=='build_map_bgm')]
assert ast.dump(a)==ast.dump(ast.parse((B/'before/tools/build_preview.py').read_text()))
patch=''
for p in sorted(C.rglob('*')):
 if p.is_file():
  n=str(p.relative_to(C));before=(B/'before'/n).read_text() if (B/'before'/n).exists() else ''
  patch+=''.join(difflib.unified_diff(before.splitlines(True),p.read_text().splitlines(True),fromfile='a/'+n if before else '/dev/null',tofile='b/'+n))
(B/'integration.patch').write_text(patch)
result=dict(status='offline_integration_checks_passed',new_unittest_cases=r.testsRun,old_cache_files_verified_unchanged=len(old),candidate_manifest_count=len(manifest),builder_identical_to_t1483=True,preview_old_ast_unchanged_after_removing_one_call=True,public_sources_unchanged=True,no_playback=True,no_public_cache_write=True)
(B/'checks.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
