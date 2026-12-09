from pathlib import Path
exec(compile(Path('/private/tmp/t1052-root-review/probe.py').read_text().split('results=[]')[0],'synthetic-definitions','exec'),globals())
results=[]
for old_generation in (False,True):
 q=create();used(q);before=deepcopy(q.input_state);q.prewrite('/api/resync',{'epoch':100},before,dispatch=True);q.report['requests'].append({'path':'/api/resync','body':{'epoch':100}})
 after=deepcopy(before);after.update(epoch=101,retry=1,entry_generation=9 if old_generation else 10,last_event_id=52,bridge_ms=400);after['world']['player']['entity_id']=8;after['transport']['last_close']=deepcopy(q.recovery['origin_close']);q.input_state=after
 q.journal.write_text(json.dumps({'id':51,'type':'login_status','epoch':101,'bridge_ms':390,'stage':'manager_auth','shape':'valid','result':1})+'\n')
 def evaluate(*args):
  route=Route('/api/logout',{});q.guard(route);assert route.continued
  closed=deepcopy(q.input_state);closed.update(epoch=102,ready=False,connected=False,phase='offline',world=None,latest=[],pending=None);closed['transport'].update(zone_connections=0,zone_port=None,handoffs=[],last_close={'epoch':101,'complete':True,'roles':['login','manager','zone']});q.input_state=closed
 q.page=SimpleNamespace(evaluate=evaluate);q.wait=lambda pred:deepcopy(q.input_state) if pred(q.input_state) else (_ for _ in ()).throw(AssertionError('not closed'))
 error=None
 try:q.close()
 except Exception as e:error=str(e)
 results.append({'case':'stale_entry_cleanup' if old_generation else 'new_entry_cleanup','accepted':error is None,'error':error,'logout_count':sum(x['path']=='/api/logout' for x in q.report['requests']),'context':q.context,'owned':q.owned})
print(json.dumps(results,indent=2));(OUT/'probe-recovered-close-results.json').write_text(json.dumps(results,indent=2))
