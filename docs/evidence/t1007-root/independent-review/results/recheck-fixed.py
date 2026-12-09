from pathlib import Path
root=Path(__file__).resolve().parents[1]
source=(root/'probe.py').read_text().replace("str(ROOT/'gateway')", "str(ROOT/'results/fixed'),str(ROOT/'gateway')").replace('asyncio.run(main())','')
env=dict(__file__=str(root/'probe.py'),__name__='fixed_probe')
exec(compile(source,str(root/'probe.py'),'exec'),env)
exec('''
async def recheck(t):
 clock=[1000]
 with patch.object(bridge,'now',lambda:clock[0]):
  lock,task=await t.queued()
  await t.alarm()
  assert t.b.skill_cooldown_until==0 and not t.result()['success_observed']
  clock[0]=2000;lock.release();await task
  await t.mp();await t.alarm();await t.effect([(23,8)])
 receipts=[deepcopy(e['operation']) for e in t.b.events if e['type']=='skill_operation' and e['operation'].get('kind')=='owner_cleanse']
 assert all(r['started_ms']==1000 for r in receipts)
 assert receipts[-1]['status']=='confirmed'
 assert t.b.skill_cooldown_until==5000
 assert t.b.skill_started_ms==2000
 (ROOT/'results/fixed/receipts.json').write_text(json.dumps(receipts,indent=2))
 return dict(started=[r['started_ms'] for r in receipts],statuses=[r['status'] for r in receipts],writes=len(t.frames),write_ms=t.b.skill_started_ms,cooldown_until=t.b.skill_cooldown_until,prewrite99_counted=False)
async def run_fixed():
 await case('fixed_public_timing_receipts',recheck)
 (ROOT/'results/fixed/python.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))
asyncio.run(run_fixed())
''',env)
