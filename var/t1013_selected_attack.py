"""Root finite two selected-member attacks; shared OwnedSession, no retry or economic action."""
import sys,json,time,hashlib,subprocess
from copy import deepcopy
from pathlib import Path
ROOT=Path('/Users/jun/Repos/lrmm-web');sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
from live_owned_session import OwnedSession,ORIGIN,require,source_hashes
from owner_weaken_assets import check as asset_check
from test_owner_weaken_live import reviewed_assets
from test_pet_target_live import ready,read_rows
from test_pet_heal_live import writes
from gameplay import attack_event
from protocol import decode_update
from entry import map_entry
from playwright.sync_api import sync_playwright
EXTRA=('var/t1013_selected_attack.py','docs/tasks/T1013-selected-member-attack.md','tests/browser/owner_weaken_assets.py','tests/browser/test_owner_weaken_live.py','tests/browser/test_pet_target_live.py','tests/browser/test_pet_heal_live.py')
CANDIDATE=r'''slot=>{const v=worldPreview,c=v.memberContext(),a=[v.sim.player,...v.sim.pets].find(x=>x.serverSlot===slot),m=v.live.motion.get(slot),meta=v.liveWorld.map_collision.metadata_b64;const bytes=Uint8Array.from(atob(meta),c=>c.charCodeAt(0)),dv=new DataView(bytes.buffer),interior=p=>dv.getUint16(2*(p.x*256+p.y),true)<100;const selection=memberSelectionUI.snapshot();if(!c.ready||!a||!m||selection.mode!=='single'||selection.actors[0].slot!==slot||v.live.pending.size||a.action||a.route.length||a.segment)throw Error('Current selected actor not stationary');const candidates=Object.values(gameplay.world.entities).filter(e=>e.kind===4&&e.resource===1&&e.hp===17&&e.status!==1&&e.cell&&e.id<=1023).map(e=>{const goal={x:e.cell[0],y:e.cell[1]},goals=[goal,...(e.target?[{x:e.target[0],y:e.target[1]}]:[])],paths=goals.flatMap(g=>[a.cell,{x:m.cell[0],y:m.cell[1]}].map(start=>v.nav.findNative(start,g,slot?1:0)));return {entity:e,paths,distance:Math.max(Math.abs(a.cell.x-goal.x),Math.abs(a.cell.y-goal.y))}}).filter(x=>x.distance<=24&&x.paths.every(p=>p.status==='ok'&&p.path.length<=25&&p.path.every(interior))).sort((x,y)=>x.distance-y.distance||x.entity.id-y.entity.id);return {selection,actor:{slot,generation:m.generation,cell:m.cell,target:m.target},candidates};}'''
def packets(rows,epoch,until=None):
 return [bytes.fromhex(q['data'])for q in rows if q['epoch']==epoch and (until is None or q['received_ms']<=until)]
def actors(s):return {'owner':s['world']['player'],**{k:p for k,p in s['world']['pets'].items()if k.startswith('0:')}}
def normalize_experience(initial,s,rows):
 c=deepcopy(s);proof=[];ps=packets(rows,s['epoch'],s['bridge_ms'])
 require(not any(b[0]==0xb8 for b in ps),'Level/stat growth outside bounded attack scope')
 for key,a in actors(c).items():
  original=actors(initial)[key]['experience'];kind=3 if key=='owner'else int(key[2:]);values=[str(int.from_bytes(b[2:],'little'))for b in ps if b[:2]==bytes((0xb6,kind))and len(b)==10]
  require(all(int(x)>=int(y)for x,y in zip(values,[original]+values[:-1])),'Experience not monotonic')
  require(a['experience']==(values[-1]if values else original),'Experience differs from actual B6')
  if a['experience']!=original:proof.append(dict(actor=key,before=original,after=a['experience'],values=values))
  a['experience']=original
 return c,proof

def run(out):
 out.mkdir(exist_ok=False);raw=ROOT/'var/transition-packets.ndjson';offset=raw.stat().st_size
 r=dict(status='running',actual_game_server=True,synthetic_events=False,source_commit=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),gateway_pid_attested=4338,limits=['At most one actor1 and one actor3 normal attack; no retry/move/cast/economy/pickup','Attack HP is original7B/7C projection; death and B6 separately required','No HPMP persistence, exact Windows or complete battle claim'])
 initial=previous=counts=None;started=time.monotonic()
 with sync_playwright()as pw:
  browser=pw.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless=True)
  x=OwnedSession(browser.new_page(viewport={'width':1440,'height':1100}),out,r,extra_sources=EXTRA)
  def assets(label,s):
   nonlocal previous
   observed=read_rows(raw,offset);current,xp=normalize_experience(initial,s,observed);prior,_=normalize_experience(initial,previous,observed)
   result=asset_check(initial,prior,current,prepared=True,skill=9);r.setdefault('asset_checks',[]).append(dict(step=label,report=result,experience_proof=xp));x.save();reviewed_assets(result);previous=deepcopy(s)
  def budget(s,n):
   expected=deepcopy(counts)
   if n:expected['zone:send:122']=expected.get('zone:send:122',0)+n
   require(writes(s)==expected,'Unexpected original outbound command or count')
  try:
   p=x.page;p.goto(ORIGIN+'/',wait_until='domcontentloaded');p.wait_for_function('!!window.worldPreview?.live&&!!window.memberSelectionUI')
   x.select_owned_character(0,'arlen1707');s=x.wait(ready);x.snapshot('fresh_entry',s)
   require(s['world']['map']=='003'and s['world']['player']['effects']in([],[dict(kind=29,slot=14)])and s['pending']is None,'Fresh003/effect authority differs')
   entry=[map_entry(b,0)for b in packets(read_rows(raw,offset),s['epoch'])if b[0]==0x66];require(len(entry)==1 and entry[0]['player']['effects']==s['world']['player']['effects'],'Fresh unique original66 differs')
   require(s['world']['player']['gold']==4169084835 and s['world']['skill_points']==80 and s['world']['inventory']['pocket']['1']['item']==8593 and s['world']['inventory']['pocket']['1']['count']==94,'Known GP/SP/scroll preimage differs')
   initial=previous=deepcopy(s);counts=writes(s);assets('fresh_assets',s)
   for n,(slot,actor,digit) in enumerate(((2,1,'3'),(0,3,'1'))):
    require(time.monotonic()-started<550,'Finite runtime budget')
    p.wait_for_function('worldPreview.live.ready&&worldPreview.memberContext().ready&&!gameplay.busy&&!worldPreview.live.pending.size',timeout=20000)
    p.evaluate('document.activeElement?.blur()');p.keyboard.press(digit)
    p.wait_for_function('slot=>('+CANDIDATE+')(slot).candidates.length>0',arg=slot,timeout=20000)
    diagnostic=p.evaluate(CANDIDATE,slot);r.setdefault('candidates',[]).append(diagnostic);x.save();require(diagnostic['candidates'],'No current bounded stationary resource1 candidate; zero further command')
    target=deepcopy(diagnostic['candidates'][0]['entity']);p.locator('#monster-list').select_option(target['key'])
    before=x.snapshot('before_attack_'+str(actor));assets('before_attack_'+str(actor),before);budget(before,n)
    e=before['world']['entities'].get(target['key']);require(e and all(e.get(k)==target.get(k)for k in('key','resource','entry_generation','cell','target','hp'))and e.get('status')!=1,'Selected current target changed; no send')
    untouched={u['slot']:{k:deepcopy(u[k])for k in('cell','target','generation')}for u in before['latest']if u['slot']!=slot}
    selection=p.evaluate('memberSelectionUI.snapshot()');require(selection['mode']=='single'and selection['actors']==[dict(slot=slot,generation=diagnostic['actor']['generation'])],'Selected member identity drift')
    body=dict(target=target['key'],actor=actor,epoch=before['epoch'])
    if actor<3:body['generation']=before['world']['pets'][f'0:{actor}']['generation']
    floor=len(read_rows(raw,offset));x.shot('selected-before-'+str(actor));x.click('#battle-attack','/api/attack',body)
    after=x.wait(lambda q:q['epoch']==before['epoch']and ready(q)and (q['world']['entities'].get(target['key'],{}).get('status')==1 or target['key']not in q['world']['entities']),timeout=20)
    p.wait_for_timeout(500);after=x.snapshot('after_attack_'+str(actor));rows=read_rows(raw,offset)[floor:];bs=packets(rows,after['epoch'],after['bridge_ms'])
    source=f'{actor}:{after["world"]["player"]["entity_id"]}';combat=[dict(packet=b.hex(),event=attack_event(b,after['world']['player']['entity_id']))for b in bs if b[0]in(0x7b,0x7c)]
    hits=[v for v in combat if v['event']['target']==target['key']and v['event']['damage']>0]
    require(hits and all(v['event']['source']==source for v in hits),'No unique selected-member positive damage or competing attack')
    require(all(v['event']['source']==source for v in combat if v['event']['source'].split(':')[-1]==str(after['world']['player']['entity_id'])and int(v['event']['source'].split(':')[0])<=3),'Unselected owned actor attacked')
    deaths=[b.hex()for b in bs if len(b)==11 and b[0]==0x6e and int.from_bytes(b[1:3],'little')>>13==4 and int.from_bytes(b[1:3],'little')&8191==target['id']and b[3]==1]
    require(len(deaths)==1,'Unique actual same-target6E death required')
    for u in after['latest']:
     if u['slot']in untouched:require({k:u[k]for k in('cell','target','generation')}==untouched[u['slot']],'Unselected actor authoritative motion changed')
    r.setdefault('fights',[]).append(dict(actor=actor,slot=slot,selection=selection,target=target,http_body=body,positive_hits=hits,original_death=deaths,unselected_motion_unchanged=True,raw_rows=rows))
    budget(after,n+1);assets('after_attack_'+str(actor),after);x.shot('server-result-'+str(actor));x.save()
   count=len(r['requests']);p.reload(wait_until='domcontentloaded');p.wait_for_function('worldPreview.live.ready&&memberSelectionUI.snapshot().mode==="all"',timeout=30000)
   after=x.snapshot('hard_refreshed');assets('hard_refreshed',after);budget(after,2);require(len(r['requests'])==count,'Hard refresh replayed a command');x.shot('hard-refreshed');x.close()
   require([q['path']for q in r['requests']]==['/api/login','/api/characters/select','/api/attack','/api/attack','/api/logout'],'Unexpected exact HTTP sequence')
   require(not r['errors'],'Browser errors');r['status']='passed'
  except Exception as e:
   r.update(status='stopped_requires_root_review',failure=dict(type=type(e).__name__,message=str(e)[:600]if isinstance(e,AssertionError)else''))
   try:x.snapshot('failed_current')
   except Exception:pass
  finally:
   try:
    if not(x.owned and r['requests']and r['requests'][-1]['path']=='/api/logout'):x.close()
   except Exception as e:r['cleanup_error']=type(e).__name__
   data=''.join(json.dumps(q)+'\n'for q in read_rows(raw,offset)).encode();(out/'packets.ndjson').write_bytes(data);r['raw_sha256']=hashlib.sha256(data).hexdigest();r['source_hashes_stable']=source_hashes(EXTRA)==x.source;x.save();browser.close()
 print(json.dumps({k:r.get(k)for k in('status','failure','ended_offline','cleanup_error','source_hashes_stable')},ensure_ascii=False));return int(r['status']!='passed')
if __name__=='__main__':
 require(sys.argv[1:]==['--execute'],'Root explicit execution only');raise SystemExit(run(ROOT/'var/t1013-selected-attack03'))
