"""Actual925 entry plus explicitly synthetic route/rejection cases; no live claims."""
from pathlib import Path
from copy import deepcopy
import sys,importlib.util,json,unittest,base64,collections
ROOT=Path(__file__).resolve().parents[2];OUT=Path(__file__).parent
sys.dont_write_bytecode=True
sys.path[:0]=[str(ROOT/'tests/unit'),str(ROOT/'tests/browser'),str(ROOT/'gateway')]
import counter_learning_assets as c
import slot2_exit_assets as e
import slot2_route023_assets as d
from test_fireball_growth_actual_replay import read_case

def actual():
 r,rows,_=read_case('t1656-actual-growth-batch');s=deepcopy(next(x['state']for x in r['steps']if x['step']=='fresh_entry'))
 return s,deepcopy(c.prefix(s,rows))

def synthetic_start(map_id='003'):
 # Current actual925 complete schema and original entry packets; the route
 # coordinates/map/collision are explicitly synthetic, no later live claim.
 s,rows=actual();s['world']['entities']={};s['world'].pop('entity_generation',None)
 rows=[r for r in rows if bytes.fromhex(r['data'])[0]not in c.VISIBILITY|{0x78}]
 s['packet_counts']={k:v for k,v in s['packet_counts'].items()if not(k.startswith('zone:receive:')and int(k.split(':')[-1])in c.VISIBILITY|{0x78})}
 start=[69,26]if map_id=='003'else[229,182];s['world']['map']=map_id;s['world']['player']['cell']=deepcopy(start)
 s['latest'][0]['cell']=deepcopy(start);s['latest'][0]['target']=deepcopy(start)
 for r in rows:
  if r['data'].startswith('66'):
   b=bytearray.fromhex(r['data']);b[21:23]=int(map_id).to_bytes(2,'little');b[23:25]=bytes(start);r['data']=b.hex()
 meta=s['world']['map_collision'];data=bytearray(131072);attr,bounds,_,_=d.GATES[map_id]
 for x in range(bounds[0],bounds[1]+1):
  for y in range(bounds[2],bounds[3]+1):data[2*(x*256+y):2*(x*256+y)+2]=attr.to_bytes(2,'little')
 meta.update(map=map_id,metadata_b64=base64.b64encode(data).decode())
 if map_id=='006':s['transport']['zone_port']=20168
 return s,rows

def moved(before,rows,*,gate=False,target=None):
 s=deepcopy(before);raw=deepcopy(rows);t=before['bridge_ms'];start=before['latest'][0]['target']
 target=target or (([69,27]if before['world']['map']=='003'else[230,182])if gate else[start[0]-1,start[1]])
 body={'epoch':before['epoch'],'actors':[dict(slot=0,generation=before['latest'][0]['generation'],target=target)]}
 def path(start,end):
  result=[deepcopy(start)]
  while result[-1]!=end:
   prev=result[-1];result.append([prev[i]+(1 if end[i]>prev[i]else -1 if end[i]<prev[i]else 0)for i in(0,1)])
  return result
 geo=dict(local_start=deepcopy(start),local_path=path(start,target),reported_path=path(before['latest'][0]['cell'],target))
 b=bytes([0x75,*start,*target])+int(before['latest'][0]['deadline']+100).to_bytes(4,'little')
 raw.append(dict(epoch=s['epoch'],received_ms=t+1,data=b.hex()))
 s['packet_counts']['zone:receive:117']=s['packet_counts'].get('zone:receive:117',0)+1;s['packet_counts']['zone:send:114']=s['packet_counts'].get('zone:send:114',0)+1
 s['latest'][0].update({k:v for k,v in c.decode_update(b).items()if k!='budget'},received_ms=t+1)
 s['bridge_ms']=t+2
 request=[dict(path='/api/move',body=deepcopy(body),http_status=200)]
 if not gate:return s,body,request,raw,geo
 oldepoch=s['epoch'];source=s['world']['map'];dest=d.GATES[source][2];arrival=d.GATES[source][3];point=[arrival[0],arrival[2]]
 raw.append(dict(epoch=oldepoch,received_ms=t+2,data='b0'));s['packet_counts']['zone:receive:176']=s['packet_counts'].get('zone:receive:176',0)+1
 s['epoch']+=1;s['entry_generation']+=1;s['world']['map']=dest;s['world']['player']['cell']=deepcopy(point);s['world']['player']['entity_id']+=1
 s['world']['skill_effects'].update(epoch=s['epoch'],entity=s['world']['player']['entity_id'])
 s['latest'][0].update(cell=deepcopy(point),target=deepcopy(point),received_ms=t+10,deadline=before['latest'][0]['deadline'])
 s['world']['map_collision'].update(epoch=s['epoch'],entry_generation=s['entry_generation'],map=dest)
 new=[]
 for i,r in enumerate([r for r in rows if r['epoch']==oldepoch and bytes.fromhex(r['data'])[0]in c.ENTRY]):
  q=deepcopy(r);q.update(epoch=s['epoch'],received_ms=t+10+i);b=bytearray.fromhex(q['data'])
  if b[0]==0x66:
   b[5:7]=s['world']['player']['entity_id'].to_bytes(2,'little');b[21:23]=int(dest).to_bytes(2,'little');b[23:25]=bytes(point)
  q['data']=b.hex();new.append(q)
 for i,q in enumerate(new):
  if q['data'].startswith('46')and 'redactions'not in q:q['received_ms']=new[i-1]['received_ms']
 for q in c.logical_rows(new):
  k='zone:receive:'+str(bytes.fromhex(q['data'])[0]);s['packet_counts'][k]=s['packet_counts'].get(k,0)+1
 # Production CE readiness counter has no captured payload.
 s['packet_counts']['zone:receive:206']+=1
 s['packet_counts']['zone:send:105']+=1;raw.extend(new);s['bridge_ms']=t+50
 transition=dict(epoch=s['epoch'],previous_epoch=oldepoch,from_map=source,to_map=dest,cell=point,started_ms=t+2,completed_ms=t+45)
 if source=='003':
  transition['new_zone_connection']=True
  for key in('zone:receive:177','zone:receive:101','zone:send:100'):s['packet_counts'][key]=s['packet_counts'].get(key,0)+1
  tr=s['transport'];tr['zone_connections']+=1;tr['zone_port']=20168
  tr['handoffs'].append(dict(from_port=20167,to_port=20168,received_ms=t+3,authenticated_ms=t+4))
 s['transitions'].append(transition)
 s['latest'][0]['deadline']=c.map_entry(bytes.fromhex(next(q['data']for q in new if q['data'].startswith('66'))),0)['clock']['server_tick']
 data=bytearray(131072)
 if dest in d.GATES:
  attr,bounds,_,_=d.GATES[dest]
  for x in range(bounds[0],bounds[1]+1):
   for y in range(bounds[2],bounds[3]+1):data[2*(x*256+y):2*(x*256+y)+2]=attr.to_bytes(2,'little')
 s['world']['map_collision']['metadata_b64']=base64.b64encode(data).decode()
 return s,body,request,raw,geo

class Checks(unittest.TestCase):
 def test_actual925_current_entry_no_business(self):
  s,rows=actual();g=d.Route023Assets(s,rows);self.assertTrue(g.observe(s,rows)['full_assets_verified'])
 def test_synthetic_both_original_gate_transports(self):
  for map_id in('003','006'):
   s,rows=synthetic_start(map_id);g=d.Route023Assets(s,rows);args=moved(s,rows,gate=True);snapshot=deepcopy(args)
   p=g.accept_move(*args,final_gate=True);self.assertTrue(p['full_assets_verified']);self.assertFalse(p['ownership_adopted']);self.assertFalse(p['b1_payload_verified']);self.assertEqual(args,snapshot)
   self.assertTrue(g.observe(args[0],args[3])['full_assets_verified'])
 def test_synthetic_normal_move_and_old_prefix_immutable(self):
  s,rows=synthetic_start();g=d.Route023Assets(s,rows);args=moved(s,rows);p=g.accept_move(*args);self.assertTrue(p['full_assets_verified'])
  bad=deepcopy(args[3]);bad[0]['data']=bad[0]['data'][:-2]+'ff'
  with self.assertRaises(AssertionError):g.observe(args[0],bad)
 def test_continuous_two_gates_and_explicit023_interior_only(self):
  s,rows=synthetic_start();g=d.Route023Assets(s,rows,allow_terminal_interior=True)
  args=moved(s,rows,gate=True);g.accept_move(*args,final_gate=True);s,rows=args[0],args[3]
  # Synthetic ordinary006 small native segments, same ledger/window/counters.
  while s['latest'][0]['target']!=[229,182]:
   start=s['latest'][0]['target'];target=[start[i]+max(-14,min(14,[229,182][i]-start[i]))for i in(0,1)]
   args=moved(s,rows,target=target);g.accept_move(*args);s,rows=args[0],args[3]
  args=moved(s,rows,gate=True);g.accept_move(*args,final_gate=True);s,rows=args[0],args[3]
  self.assertTrue(g.arrived);self.assertEqual(s['world']['map'],'023')
  args=moved(s,rows);self.assertTrue(g.accept_move(*args)['full_assets_verified'])
  with self.assertRaises(AssertionError):g.accept_move(*moved(args[0],args[3]),final_gate=True)
  h=d.Route023Assets(*synthetic_start())
  h.arrived=True
  with self.assertRaises(AssertionError):h.accept_move(*moved(h.previous,h._all))
 def test_sameentry_ce_unknown_and_new66_rollback_reject(self):
  s,rows=synthetic_start();g=d.Route023Assets(s,rows)
  for op in(0xce,0x99):
   bad=deepcopy(s);bad['bridge_ms']+=2;key='zone:receive:'+str(op);bad['packet_counts'][key]=bad['packet_counts'].get(key,0)+1
   with self.assertRaises(AssertionError):g.observe(bad,rows)
  a,b,r,rs,geo=moved(s,rows,gate=True);a['world']['player']['stats'][11]-=1
  q=next(x for x in rs if x['epoch']==a['epoch']and x['data'].startswith('66'));wire=bytearray.fromhex(q['data']);wire[80:82]=a['world']['player']['stats'][11].to_bytes(2,'little');q['data']=wire.hex()
  with self.assertRaisesRegex(AssertionError,'New66 full native owner'):g.accept_move(a,b,r,rs,geo,final_gate=True)
 def test_gate_rejects_hp_timer_counter_handoff_body_and_raw_mutations(self):
  for kind in('hp','timer','counter','handoff','generation','raw_target','missing_b0','foreign_gate','extra_write'):
   s,rows=synthetic_start();g=d.Route023Assets(s,rows);a,b,r,rs,geo=moved(s,rows,gate=True)
   if kind=='hp':a['world']['player']['stats'][11]-=1
   elif kind=='timer':a['world']['inventory']['pocket']['0']['duration']-=1
   elif kind=='counter':a['packet_counts']['zone:receive:177']=0
   elif kind=='handoff':a['transport']['handoffs'][0]['to_port']=20167
   elif kind=='generation':b['actors'][0]['generation']=99;r[0]['body']=deepcopy(b)
   elif kind=='raw_target':next(x for x in rs if x['data'].startswith('75'))['data']='75451a461b00000000'
   elif kind=='missing_b0':rs.remove(next(x for x in rs if x['data']=='b0'))
   elif kind=='foreign_gate':b['actors'][0]['target']=[1,1];r[0]['body']=deepcopy(b)
   else:a['packet_counts']['zone:send:152']=1
   with self.subTest(kind=kind),self.assertRaises((AssertionError,ValueError)):
    g.accept_move(a,b,r,rs,geo,final_gate=True)
 def test_empty_generation_only_real_zero_visibility(self):
  s,rows=synthetic_start();d.Route023Assets(s,rows)
  for value in(True,1,-1):
   bad=deepcopy(s);bad['world']['entity_generation']=value
   with self.assertRaises(AssertionError):d.Route023Assets(bad,rows)
  bad=deepcopy(s);bad['world']['entities']={'5:1':{'kind':5}}
  with self.assertRaises(AssertionError):d.Route023Assets(bad,rows)
 def test_boundaries_default_and_terminal(self):
  s,rows=synthetic_start();g=d.Route023Assets(s,rows)
  bad=deepcopy(s);bad['bridge_ms']+=1800001
  with self.assertRaises(AssertionError):g.observe(bad,rows)
  with self.assertRaises(AssertionError):c.current(s) # default057 unchanged
  args=moved(s,rows);g.records=[None]*140
  with self.assertRaises(AssertionError):g.accept_move(*args)

if __name__=='__main__':unittest.main(verbosity=2)
