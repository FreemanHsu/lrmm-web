"""Opt-in: ONE real full-HP self-heal, no movement or item/pet operations.

Main-agent exclusive lease; expected configured cost70MP. Never retries 98.
Captures structured replies only, never authentication or the private 98 tail.
"""
import argparse,hashlib,json,os,subprocess,urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[2]
def state():return json.load(urllib.request.urlopen('http://127.0.0.1:18800/api/state',timeout=5))
def assets(world):
 return {'pets':sorted([p['storage'],p['slot'],p['resource']] for p in world['pets'].values()),
         'items':sorted([d['item'],kind,int(slot),d['count']] for name,kind in [('pocket',0),('equipment',2)] for slot,d in world['inventory'][name].items())}
def main():
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',default='var/selfheal-live');args=parser.parse_args()
 out=(ROOT/args.output).resolve();assert out.is_relative_to(ROOT/'var');out.mkdir(parents=True,exist_ok=False)
 initial=state();assert initial['phase']=='offline' and not initial['connected']
 log=ROOT/'var/standalone-events.ndjson';offset=log.stat().st_size if log.exists() else 0
 report={'status':'running','actual_game_server':True,'one_self_heal_only':True,'ended_offline':False,'requests':[],'js_errors':[],
         'commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()}
 files=['gateway/client.py','gateway/standalone.py','gateway/skill_session.py','gateway/skill_intent.py','gateway/skill_cast.py',
        'web/gameplay-ui.js','web/skill-ui.js','web/live-connection.js',str(Path(__file__).relative_to(ROOT))]
 report['source_sha256']={f:hashlib.sha256((ROOT/f).read_bytes()).hexdigest() for f in files}
 try:
  with sync_playwright() as p:
   browser=p.chromium.launch(executable_path=os.environ.get('LRMM_CHROME','/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'),headless=True)
   page=browser.new_page(viewport={'width':1440,'height':1100});page.on('pageerror',lambda e:report['js_errors'].append(str(e)))
   def request(r):
    if r.url.endswith('/api/skill/self-heal'):
     body=r.post_data_json;assert set(body)=={'epoch','request_id','expected'}
     report['requests'].append(body)
   page.on('request',request);started=False
   try:
    page.goto('http://127.0.0.1:18800/');page.wait_for_function('!!window.gameplay')
    started=True;page.locator('#live-connect').click()
    page.wait_for_function('worldPreview.live.ready && gameplay.world?.skills_snapshot_complete',timeout=45000)
    before=state();w=before['world'];stats=w['player']['stats'];baseline=assets(w)
    assert len(baseline['pets'])==8 and len(baseline['items'])==30
    assert 0<stats[10]==stats[12] and stats[11]==stats[13] and stats[11]>=70
    assert any(row['skill']==6 and row['level']==5 for row in w['skills'])
    report['before']={'epoch':before['epoch'],'map':w['map'],'cell':w['player']['cell'],'stats':stats,'assets':baseline,'skills':w['skills']}
    page.locator('#skills-toggle').click()
    page.locator('#skill-self-select').click();page.locator('#skill-self-cancel').click()
    assert not report['requests'];assert state()['packet_counts'].get('zone:send:152',0)==0
    page.locator('#skill-self-select').click();page.locator('#skill-self-cast').click()
    page.wait_for_function('gameplay.world?.skill_operation && gameplay.world.skill_operation.status!=="pending"',timeout=15000)
    operation=page.evaluate('gameplay.world.skill_operation');report['operation']=operation
    assert operation['status']=='confirmed',operation
    assert operation['hp_observed'] and operation['mp_observed'] and operation['success_observed']
    assert len(report['requests'])==1
    current=state();assert current['packet_counts'].get('zone:send:152',0)==1
    report['after']={'epoch':current['epoch'],'stats':current['world']['player']['stats'],'assets':assets(current['world'])}
    assert report['after']['assets']==baseline
    with log.open('rb') as f:f.seek(offset);events=[json.loads(line) for line in f if line.strip()]
    begin=next(i for i,e in enumerate(events) if e.get('type')=='skill_operation' and e.get('operation',{}).get('request_id')==operation['request_id'])
    end=next(i for i,e in enumerate(events) if e.get('type')=='skill_operation' and e.get('operation',{}).get('request_id')==operation['request_id'] and e['operation']['status']=='confirmed')
    relevant=[e for e in events[begin:end+1] if e.get('type') in ('skill_result','skill_operation') or e.get('type')=='vitals' and e.get('actor_kind')==3 and e.get('index') in (10,11)]
    report['confirmation_events']=relevant
    hp=next(e for e in relevant if e['type']=='vitals' and e['index']==10)
    mp=next(e for e in relevant if e['type']=='vitals' and e['index']==11)
    alarm=next(e for e in relevant if e['type']=='skill_result' and e['skill']==6 and e['raw_result']==1)
    assert hp['value']==stats[10] and mp['value']==stats[11]-70
    assert hp['id']<mp['id']<alarm['id'];report['observed_mp_cost']=stats[11]-mp['value']
    page.locator('#skills-panel').screenshot(path=str(out/'actual-selfheal.png'))
    cached=page.evaluate('body=>worldPreview.live.post("/api/skill/self-heal",body)',report['requests'][0])
    assert cached['status']=='confirmed' and cached['request_id']==operation['request_id']
    assert state()['packet_counts'].get('zone:send:152',0)==1
    report['same_id_no_replay']=True
    rejected=page.evaluate('async body=>{try{await worldPreview.live.post("/api/skill/self-heal",{...body,epoch:body.epoch-1});return false}catch(e){return e.serverRejected===true}}',report['requests'][0])
    assert rejected;report['old_epoch_rejected']=True
    counts=state()['packet_counts'];report['send_counts']={str(op):counts.get('zone:send:'+str(op),0) for op in [0x48,0x72,0x7a,0x81,0x84,0x88,0x89,0x98,0xa6]}
    assert report['send_counts']['152']==1 and sum(report['send_counts'].values())==1
    epoch=current['epoch'];page.evaluate('async()=>{await worldPreview.live.disconnect();await worldPreview.live.connect()}')
    page.wait_for_function('(old)=>worldPreview.live.ready && worldPreview.live.epoch>old',arg=epoch,timeout=45000)
    after=state();assert assets(after['world'])==baseline
    assert after['world']['skills']==w['skills'] and after['world']['player']['hp']==stats[12]
    assert after['packet_counts'].get('zone:send:152',0)==0
    report['relogin']={'epoch':after['epoch'],'stats':after['world']['player']['stats'],'assets_unchanged':True,'no_cast_replay':True}
    assert not report['js_errors'];report['status']='passed'
    report['limits']=['One full-HP normal cast only; no live rejection or partial-disconnect boundary in this test','MP can regenerate; relogin is not an exact MP persistence or SQL assertion','No own9A required; no Windows animation or sound comparison']
   finally:
    last=state();report['before_cleanup']={'phase':last['phase'],'epoch':last['epoch'],'packet_counts':{k:v for k,v in last['packet_counts'].items() if k.startswith('zone:send:')},'skill_operation':(last.get('world') or {}).get('skill_operation')}
    with log.open('rb') as f:
     f.seek(offset);all_events=[json.loads(line) for line in f if line.strip()]
    report['observed_events']=[e for e in all_events if e.get('type') in ('skill_operation','skill_result','phase') or e.get('type')=='vitals' and e.get('actor_kind')==3 and e.get('index') in (10,11)]
    if started:page.evaluate('async()=>{await worldPreview.live.disconnect()}')
    report['ended_offline']=state()['phase']=='offline';browser.close()
 except BaseException as error:
  report.update(status='failed',error=type(error).__name__+': '+str(error));raise
 finally:
  (out/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
  print(json.dumps({k:report.get(k) for k in ['status','ended_offline','observed_mp_cost','same_id_no_replay','send_counts']}))

if __name__=='__main__':main()
