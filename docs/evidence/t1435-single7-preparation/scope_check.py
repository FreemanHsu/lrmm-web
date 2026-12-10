from pathlib import Path
import ast,hashlib,json
P=Path(__file__).resolve().parent;ROOT=P.parents[1]
a=(P/'driver-before.py').read_text();b=(P/'test_self_effect_family_live.py').read_text()
def definitions(s):return {n.name:ast.get_source_segment(s,n)for n in ast.parse(s).body if isinstance(n,(ast.FunctionDef,ast.ClassDef))}
a_defs,b_defs=definitions(a),definitions(b)
assert all(b_defs[k]==v for k,v in a_defs.items())
assert a[a.rindex("if __name__ == '__main__':"):]==b[b.rindex("if __name__ == '__main__':"):]
assert (ROOT/'tests/browser/test_self_effect_family_live.py').read_bytes()==(P/'driver-before.py').read_bytes()
assert (ROOT/'tests/unit/test_self_effect_family_live_driver.py').read_bytes()==(P/'tests-before.py').read_bytes()
run=next(n for n in ast.parse(b).body if isinstance(n,ast.FunctionDef)and n.name=='run_single7')
source=ast.get_source_segment(b,run)
assert 'existing_assets('not in source and 'existing_entry_proof('not in source
assert 'existing_proofs('in source and 'existing_effect('in source
assert all('window.'in n.args[0].value for n in ast.walk(run)if isinstance(n,ast.Call)and isinstance(n.func,ast.Name)and n.func.id=='wait_ui'and n.args and isinstance(n.args[0],ast.Constant))
assert source.count("x.write('/api/resync'")==source.count("x.click('#skill-allocation-confirm'")==source.count("x.click('#self-evasion-cast'")==1
assert 'from single7_assets import SingleSevenAssets,allocation_proof,cast_proof'in source
out=dict(unchanged_original_definitions=list(a_defs),original_dispatch_unchanged=True,public_sources_unchanged=True,only_new_single7_business=True,raw_snapshot_cutoff=True,no_slot0_asset_exception_reused=True,existing_proofs_reused=True)
(P/'scope-checks.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out))
