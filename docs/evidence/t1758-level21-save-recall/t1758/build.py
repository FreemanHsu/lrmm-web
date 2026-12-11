from pathlib import Path
R=Path.cwd();s=(R/'var/t1750/growth_root.py').read_text().replace('t1750','t1758').replace('T1750','T1758').replace('t1749','t1757').replace('fixed955','fixed961').replace('Fixed955','Fixed961').replace('strict955','strict961').replace('live955','bounded961')
s=s.replace("DEPLOY=ROOT/'var/t1603-deployment01.json'","DEPLOY=ROOT/'var/t1756-deployment02.json'").replace('T1603 reviewed RX92 and RX5F feedback; own loopback only','T1756 reviewed BA03 capture; own loopback only')
s=s.replace('ROOT_REVIEWED=True # Root reviewed strict961 source, complete bounded961 acceptance and finite recall integration.','ROOT_REVIEWED=False # Pending root strict961 current fields and new startup review.')
a=s.index('def predecessor_offline(s):');b=s.index('\ndef attest(',a)
s=s[:a]+'''def predecessor_offline(s):
 prior_reference();prior=reference.fixed('var/t1754-growth01/report.json');lease=reference.fixed('var/t1754-lease01.json');deploy=read(DEPLOY)
 require(lease['status']=='released' and lease['offline_epoch']==962 and lease['normal_close_verified']is True and lease['report_sha256']==reference.PINS['var/t1754-growth01/report.json'],'Exact961 captured-state audit and released962')
 require(route.c.raw_equal(prior['terminal_state']['transport']['last_close'],dict(epoch=961,complete=True,roles=['login','manager','zone'])),'Actual original961 normal close')
 stop=read(ROOT/'var/t1756-stop-before.json');after=read(ROOT/'var/t1756-stop-after.json');startup=read(ROOT/'var/t1756-startup01.json')
 require(stop['status']=='verified_own_idle_runtime_no_users' and route.c.raw_equal(stop['offline_state']['transport'],prior['terminal_state']['transport']) and stop['offline_state']['epoch']==962,'Fresh old idle close matched before normal runtime restart')
 require(after['before_sha256']==sha(ROOT/'var/t1756-stop-before.json') and startup['predecessor_stop_sha256']==sha(ROOT/'var/t1756-stop-after.json') and deploy['startup_record_sha256']==sha(ROOT/'var/t1756-startup01.json'),'Exact normal stop/free ports/new startup chain')
 require(s['epoch']==963 and s['transport']['last_close']is None and all(reference.equal(s[k],deploy['offline_state'][k])for k in('mode','phase','epoch','entry_generation','retry','world','pending','transport','ready','connected','latest')),'Exact empty963 startup; no intervening login or implicit adoption')
 return s
''' +s[b:];assert 'ROOT_REVIEWED=False'in s
(R/'var/t1758/growth_root.py').write_text(s)
s=(R/'var/t1750/inspect_closure.py').read_text().replace('t1750','t1758').replace('var/t1603-deployment01.json','var/t1756-deployment02.json')
s=s.replace('extra={str(Path(p)',"extra.update({'var/t1756-stop-before.json','var/t1756-stop-after.json','var/t1756-startup01.json'})\nextra={str(Path(p)")
(R/'var/t1758/inspect_closure.py').write_text(s)
# Existing bounded synthetic root-hook/normal-recall fixture; only endpoint data changes.
s=(R/'var/t1750/root_combination.py').read_text().replace('t1750','t1758').replace('t1749','t1757').replace("assert hashlib.sha256((R/'var/t1757/entry_after_fresh.py').read_bytes()).hexdigest()=='1ed339c79bcf772968e52b2b950b97f77c440a2b78a98ed2bdb9d31b6ecff202'", "assert after_entry.base.PINS==base.PINS")
a=s.index('ft=ast.parse(');b=s.index('\nclass Fixture:',a)
s=s[:a]+'''ft=ast.parse((R/'var/t1735/check.py').read_text());env=dict(m=base,ref=base.load_reference(),deepcopy=deepcopy,dt=dt,Counter=__import__('collections').Counter,SimpleNamespace=SimpleNamespace)
exec(compile(ast.fix_missing_locations(ast.Module(body=[n for n in ft.body if isinstance(n,ast.FunctionDef)and n.name in ('future','rebuild')],type_ignores=[])),'Existing synthetic future definitions','exec'),env)
_original_future=env['future']
def future_with_current_owner():
 s,rows,kw=_original_future();role=s['world']['player']
 row=next(r for r in rows if r['data'].startswith('66'));raw=bytearray.fromhex(row['data'])
 for offset,width,key in ((25,2,'level'),(27,4,'gold'),(33,8,'experience'),(41,8,'base_experience'),(49,8,'next_experience'),(104,2,'free_points')):
  raw[offset:offset+width]=int(role[key]).to_bytes(width,'little')
 struct.pack_into('<14H',raw,58,*role['stats']);row['data']=raw.hex()
 # A new initial46 is the current4. Old actual growth46 is not a new entry row.
 keep=[];seen=0
 for row in rows:
  if row['data'].startswith('46'):
   seen+=1
   if seen>2:continue
   row['data']='460400'
  keep.append(row)
 rows=keep;env['rebuild'](s,rows)
 return s,rows,kw
env['future']=future_with_current_owner
''' +s[b:]
s=s.replace("=='84169'","=='90669'").replace('fixed955_pins','fixed961_pins')
(R/'var/t1758/root_combination.py').write_text(s)
