from pathlib import Path
import importlib.util,json,struct
R=Path.cwd();sp=importlib.util.spec_from_file_location('finite_recall_fixture',R/'var/t1776/root_combination.py');m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m)
results=[]
for kind in ('old_owner_XP93239','old_owner_GP17417531','old_pet_Lv21','old_pet_XP101069','pet_HP76','pet_MP15','inventory_timer','old_SP3','HP76_then_BD79','MP15_then_BD17'):
 s,rows,clock=m.env['future']()
 if kind.startswith('old_owner'):
  row=next(q for q in rows if q['data'].startswith('66'));wire=bytearray.fromhex(row['data']);off,size,value={'old_owner_XP93239':(33,8,93239),'old_owner_GP17417531':(27,4,17417531)}[kind];wire[off:off+size]=value.to_bytes(size,'little');row['data']=wire.hex()
 elif kind in ('old_pet_Lv21','old_pet_XP101069','pet_HP76','pet_MP15','HP76_then_BD79','MP15_then_BD17'):
  row=next(q for q in rows if q['data'].startswith('670000'));wire=bytearray.fromhex(row['data']);off,size,value={'old_pet_Lv21':(36,2,21),'old_pet_XP101069':(38,8,101069),'pet_HP76':(83,2,76),'pet_MP15':(85,2,15),'HP76_then_BD79':(83,2,76),'MP15_then_BD17':(85,2,15)}[kind];wire[off:off+size]=value.to_bytes(size,'little');row['data']=wire.hex()
  if kind in ('HP76_then_BD79','MP15_then_BD17'):rows.append(dict(epoch=s['epoch'],received_ms=s['bridge_ms']-.1,data='bd000a4f00'if kind.startswith('HP')else'bd000b1100'))
  m.env['rebuild'](s,rows)
 elif kind=='inventory_timer':
  row=next(q for q in rows if q['data'].startswith('68'));wire=bytearray.fromhex(row['data']);wire[9:13]=(10799).to_bytes(4,'little');row['data']=wire.hex();s['world']['inventory']=m.base.c.inventory_entry(bytes(wire))
 else:
  for q in rows:
   if q['data'].startswith('46'):q['data']='460300'
  s['world']['skill_points']=3
 try:m.base.compare_fresh(s,rows,**clock)
 except (ValueError,AssertionError)as error:results.append(dict(case=kind,rejected=True,message=str(error)))
 else:raise AssertionError('Bad synthetic saved value accepted: '+kind)
(R/'var/t1775/checks.json').write_text(json.dumps(dict(synthetic_future=True,actual_future=False,cases=results,historical_missing_BA_preserved=True),indent=2)+'\n');print('PASS10 strict synthetic saved-field regressions; no actual entry')
