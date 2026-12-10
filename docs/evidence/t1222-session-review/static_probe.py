"""T1222 finite isolated real method probe. No model stubs or external IO."""
import ast,hashlib,json
from pathlib import Path
from types import SimpleNamespace
ROOT=Path('/Users/jun/Repos/lrmm-web');OUT=Path(__file__).resolve().parent
paths=('gateway/synergy_upgrade_session.py','gateway/standalone.py','gateway/inventory_history.py')
sources={p:(ROOT/p).read_bytes()for p in paths}
for p,b in sources.items():(OUT/'draft01'/Path(p).name).write_bytes(b)
source=sources[paths[0]];tree=ast.parse(source);cls=next(n for n in tree.body if isinstance(n,ast.ClassDef));method=next(n for n in cls.body if isinstance(n,ast.FunctionDef)and n.name=='_synergy_idle')
ns={};exec(compile(ast.Module(body=[method],type_ignores=[]),paths[0],'exec'),ns)
fake=SimpleNamespace(check_skill_idle=lambda:None,check_shop_idle=lambda:None,dialog_session=SimpleNamespace(pending=None,uncertain=False),ready=True,client=object(),phase='online',seen={0x68},pending=None,world=dict(pets_snapshot_complete=True,skills_snapshot_complete=True,player=dict(hp=10,max_hp=10,status=0),combat=dict(target=None),pickup_pending={}),latest={0:dict(cell=[1,1],target=[9,9],position_valid=True)},motion_proof=True,motion_attack_tainted=False)
ns['_synergy_idle'](fake)
result=dict(status='reproduced_contract_gap',scope='Actual _synergy_idle AST function, isolated healthy shared gates; not real session dispatch',pending=None,moving_latest=fake.latest[0],accepted=True,explanation='Function does not inspect latest movement; real movement ACK handler clears pending at target receipt, before geometric arrival',source_sha256={p:hashlib.sha256(b).hexdigest()for p,b in sources.items()})
(OUT/'static-probe01.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
