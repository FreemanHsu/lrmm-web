from pathlib import Path
exec(compile(Path('/private/tmp/t1052-root-review/probe.py').read_text().split('results=[]')[0],'synthetic-definitions','exec'),globals())
results=[]
for name in ('arlen1707','1707120702'):
 q=create();s=deepcopy(q.input_state);s.update(epoch=101,retry=1,entry_generation=10,last_event_id=52);s['world']['player']['name']=name;origin={'epoch':100,'complete':True,'roles':['login','manager','zone']};s['transport']['last_close']=origin
 event={'id':51,'type':'login_status','epoch':101,'stage':'manager_auth','shape':'valid','result':1}
 error=None
 try:proof=rg['auth_progress'](s,[event],{},start_epoch=101,start_retry=1,origin_close=origin,expected_map='003',expected_character='arlen1707')
 except Exception as e:error=str(e)
 results.append({'case':'auth_'+name,'accepted':error is None,'error':error})
for incorrect in (False,True):
 q=create();q.context['attempt']=98
 def evaluate(*args):
  route=Route('/api/logout',{});q.guard(route);assert route.continued
  closed=deepcopy(q.input_state);closed.update(epoch=101,ready=False,connected=False,phase='offline',world=None,latest=[],pending=None);closed['transport'].update(zone_connections=0,zone_port=None,handoffs=[],last_close={'epoch':100 if incorrect else 98,'complete':True,'roles':['login','manager','zone']});q.input_state=closed
 q.page=SimpleNamespace(evaluate=evaluate);q.wait=lambda pred:deepcopy(q.input_state) if pred(q.input_state) else (_ for _ in ()).throw(AssertionError('not closed'))
 error=None
 try:q.close()
 except Exception as e:error=str(e)
 after=len(q.report['requests'])
 try:q.close()
 except Exception:pass
 results.append({'case':'close_wrong_attempt' if incorrect else 'close_exact_attempt','accepted':error is None,'error':error,'logout_count':sum(x['path']=='/api/logout' for x in q.report['requests']),'repeat_added':len(q.report['requests'])!=after})
print(json.dumps(results,indent=2));(OUT/'probe-auth-close-results.json').write_text(json.dumps(results,indent=2))
