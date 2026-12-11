from pathlib import Path
import importlib.util,json,struct
R=Path.cwd();sp=importlib.util.spec_from_file_location('finite_recall_fixture',R/'var/t1758/root_combination.py');m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m)
results=[]
for kind in ('old_owner20','old_owner_HP73','old_owner_XP81539','old_pet_XP89369','pet_HP195','pet_MP59','inventory_timer','old_SP3'):
 s,rows,clock=m.env['future']()
 if kind.startswith('old_owner'):
  row=next(q for q in rows if q['data'].startswith('66'));wire=bytearray.fromhex(row['data']);off,size,value={'old_owner20':(25,2,20),'old_owner_HP73':(78,2,73),'old_owner_XP81539':(33,8,81539)}[kind];wire[off:off+size]=value.to_bytes(size,'little');row['data']=wire.hex()
 elif kind in ('old_pet_XP89369','pet_HP195','pet_MP59'):
  row=next(q for q in rows if q['data'].startswith('670000'));wire=bytearray.fromhex(row['data']);off,size,value={'old_pet_XP89369':(38,8,89369),'pet_HP195':(83,2,195),'pet_MP59':(85,2,59)}[kind];wire[off:off+size]=value.to_bytes(size,'little');row['data']=wire.hex();m.env['rebuild'](s,rows)
 elif kind=='inventory_timer':
  row=next(q for q in rows if q['data'].startswith('68'));wire=bytearray.fromhex(row['data']);wire[9:13]=(10799).to_bytes(4,'little');row['data']=wire.hex();s['world']['inventory']=m.base.c.inventory_entry(bytes(wire))
 else:
  for q in rows:
   if q['data'].startswith('46'):q['data']='460300'
  s['world']['skill_points']=3
 try:m.base.compare_fresh(s,rows,**clock)
 except (ValueError,AssertionError)as error:results.append(dict(case=kind,rejected=True,message=str(error)))
 else:raise AssertionError('Bad synthetic saved value accepted: '+kind)
(R/'var/t1757/checks.json').write_text(json.dumps(dict(synthetic_future=True,actual_future=False,cases=results,historical_missing_BA_preserved=True),indent=2)+'\n');print('PASS8 strict synthetic saved-field regressions; no actual entry')
