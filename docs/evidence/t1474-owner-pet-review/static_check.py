import ast,hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];OUT=Path(__file__).resolve().parent
pairs=[('pet_heal_session','cast_pet_heal'),('fireball_session','cast_fireball'),('monster_stun_session','_cast_monster_target'),('area_stun_session','cast_area_stun'),('area_heal_session','cast_area_heal'),('area_damage_session','cast_area_damage'),('owner_snatcher_session','cast_owner_snatcher'),('owner_cleanse_session','cast_owner_cleanse'),('skill_session','cast_self_heal'),('self_evasion_session','_cast_self_effect'),('pet_target_session','cast_pet_target'),('pet_positive_session','cast_pet_positive')]
checks=[];pins={}
for name,method in pairs:
 p=ROOT/'gateway'/f'{name}.py';source=p.read_text();tree=ast.parse(source)
 fn=next(n for n in ast.walk(tree) if isinstance(n,ast.AsyncFunctionDef) and n.name==method)
 lock=next(n for n in ast.walk(fn) if isinstance(n,ast.AsyncWith) and any(isinstance(i.context_expr,ast.Attribute) and i.context_expr.attr=='request_lock' for i in n.items))
 refs=[n for n in ast.walk(lock) if isinstance(n,ast.Constant) and n.value=='_owner_pet_positive_history' or isinstance(n,ast.Attribute) and n.attr=='_owner_pet_positive_history']
 assert refs,(name,method)
 checks.append(dict(path=str(p.relative_to(ROOT)),method=method,method_line=fn.lineno,lock_line=lock.lineno,history_lines=sorted({n.lineno for n in refs})))
 pins[str(p.relative_to(ROOT))]=hashlib.sha256(p.read_bytes()).hexdigest()
for name in ['gateway/standalone.py','gateway/client.py','gateway/owner_pet_positive_session.py','gateway/owner_pet_positive_intent.py','docs/tasks/T1468-owner-pet-positive-contract.md']:
 p=ROOT/name;pins[name]=hashlib.sha256(p.read_bytes()).hexdigest()
s=ast.parse((ROOT/'gateway/standalone.py').read_text())
for method,count in [('observe_owner_pet_positive_owner',1),('check_owner_pet_positive_continuity',1)]:
 calls=[n for n in ast.walk(s) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr==method];assert len(calls)==count
(OUT/'history-checks.json').write_text(json.dumps(dict(status='passed',lock_sites=checks,shared_monster_entries=['cast_monster_stun','cast_owner_weaken','cast_owner_bind'],note='12 lock sites; 8 root corrective sites, no new generic dispatcher'),indent=2)+'\n')
(OUT/'source-pins.json').write_text(json.dumps(pins,indent=2)+'\n')
print('PASS: 12 true lock scopes contain new-history protection; owner/pet hook and packet-end each one static call')
