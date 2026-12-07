"""Root T527 failure follow-up: current epoch136 read-only warehouse + own logout.
No login, economic replay, SQL or process control. Original failed report retained.
"""
import argparse,hashlib,json,time,uuid,urllib.request
from pathlib import Path
import check_storage_pet_live as previous
ROOT=Path(__file__).resolve().parents[1]
REPORT=ROOT/'var/t527-pet-live-01/report.json'
SHA='74ee62586f4001f284a82229076b29e64365af192da759ee56972349b0d03d5c'
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--execute-owned-read-and-close',action='store_true');args=p.parse_args()
 assert args.execute_owned_read_and_close
 raw=REPORT.read_bytes();assert hashlib.sha256(raw).hexdigest()==SHA
 failed=json.loads(raw);assert failed['status']=='failed' and failed['failed_stage']=='withdraw'
 lease=json.loads((ROOT/'var/t527-root-lease.json').read_text());assert lease['status']=='held' and lease['gateway_pid']==96188 and lease['owner']=='root'
 out=ROOT/'var/t527-root-recovery-observation-02.json';assert not out.exists()
 result={'status':'running','actual_game_server':True,'failed_report_sha256':SHA,'source_commit':previous.selection.commit(),'tool_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'posts':[],'normal_close_verified':False}
 def save():out.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
 opener=urllib.request.build_opener(urllib.request.ProxyHandler({}));token=None
 def request(path,body=None):
  if body is not None:result['posts'].append({'path':path,'body':body});save()
  req=urllib.request.Request(previous.ORIGIN+path,data=None if body is None else json.dumps(body).encode(),headers={'Content-Type':'application/json',**({'X-Bridge-Token':token} if body is not None else {})})
  with opener.open(req,timeout=6) as response:return json.load(response)
 def owned(s):
  assert s['epoch']==136 and s['retry']==1 and s['phase']=='online' and s['ready'] is True
  assert s['world']['player']['name']=='1707120702' and s['transport']['zone_connections']==1
 def state():return request('/api/state')
 def public(s):
  owned(s);assert all(s['world'][k] is True for k in previous.base.FIELDS[-3:])
  return dict({k:previous.copy(s['world'][k]) for k in previous.base.FIELDS},epoch=s['epoch'])
 save();acquired=False
 try:
  before=state();owned(before);acquired=True;result['before']=before;save()
  token=request('/api/config').get('token');assert type(token) is str and token
  prior=next(s['public'] for s in failed['steps'] if s['step']=='fresh_slot2_full_baseline')
  previous.stable(prior,public(before),historical=True)
  assert all(before['world']['pets'][k]['record_hex']==v['record_hex'] for k,v in prior['pets'].items())
  receipt=before['storage_pet_operation'];assert receipt['request_id']==failed['intents']['withdraw']['request_id'] and receipt['status']=='conflict' and receipt['prior_session'] is True
  npc=previous.npc_target(before,True);rid=str(uuid.uuid4())
  result['open_response']=request('/api/storage/open',dict(epoch=136,request_id=rid,npc_key=npc['key'],expected_resource=84))
  deadline=time.monotonic()+8
  while True:
   after=state();owned(after);result['after']=after;save()
   if not after['storage_session']['pending']:break
   assert time.monotonic()<deadline;time.sleep(.1)
  previous.endpoints(after,npc)
  assert after['storage_session']['session_id']==rid
  previous.stable(public(before),public(after))
  assert after['storage_pet_operation']==receipt and after['storage_pet_operations']==[]
  a,b=previous.selection.counters(before),previous.selection.counters(after)
  assert b.get('zone:send:247',0)-a.get('zone:send:247',0)==1
  assert b.get('zone:receive:248',0)-a.get('zone:receive:248',0)==1
  result.update(status='current_assets_observed',complete_raw_pets_restored=True,empty_warehouse_observed=True,old_conflict_unchanged=True,no_economic_replay=True)
 finally:
  if acquired:
   current=state();owned(current)
   result['before_normal_close']=current;save()
   result['logout_response']=request('/api/logout',{})
   terminal=state();result['terminal_state']=terminal
   assert terminal['epoch']==137 and terminal['phase']=='offline' and terminal['world'] is None and terminal['transport']['zone_connections']==0
   assert terminal['transport']['last_close']==dict(epoch=136,complete=True,roles=['login','manager','zone'])
   result['normal_close_verified']=True
  save()
 print(json.dumps({'status':result['status'],'normal_close_verified':result['normal_close_verified'],'output':str(out)}))
if __name__=='__main__':main()
