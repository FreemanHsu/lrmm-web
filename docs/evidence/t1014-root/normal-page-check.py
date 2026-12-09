import sys,json,gzip
from pathlib import Path
ROOT=Path('/Users/jun/Repos/lrmm-web');sys.path.insert(0,str(ROOT/'tests/browser'))
from offline_page import run_page
history='docs/evidence/t1013-selected-attack02/report.json.gz'
def verify(p,out,r):
 state=next(x['state']for x in json.load(gzip.open(ROOT/history,'rt'))['steps']if x['step']=='fresh_entry')
 assert [(e['key'],e['resource'])for e in state['world']['entities'].values()if e['kind']==5]==[('5:0',38),('5:4',963)]
 state['world']['player']['name']='离线历史快照'
 p.evaluate('''async s=>{const v=worldPreview,l=v.live;l.close();await l.sync(s,l.generation);v.setPaused(true);const b=document.createElement('p');b.textContent='离线历史003快照 · 原版NPC资源显示验证 · 无游戏连接';b.style='color:#fff;background:#8b2635;padding:12px';document.querySelector('main').prepend(b)}''',state)
 p.wait_for_function("['npc:38','npc:963'].every(k=>gameplay.images[k]?.complete&&gameplay.images[k].naturalWidth>0)")
 result=p.evaluate('''()=>{const g=gameplay,original=g.sprite,rows=[];g.sprite=function(resource,a,status,key,kind,pose){const ok=original.call(this,resource,a,status,key,kind,pose);if(kind===5)rows.push({resource,key,namespace:this.actorResourceKey(resource,kind),name:this.actorAssets[this.actorResourceKey(resource,kind)]?.name,ok});return ok};try{worldPreview.render()}finally{g.sprite=original}return rows}''')
 assert sorted(result,key=lambda x:x['resource'])==[dict(resource=38,key='5:0',namespace='npc:38',name='守城队长',ok=True),dict(resource=963,key='5:4',namespace='npc:963',name='新手引导',ok=True)]
 r.update(historical_entry=657,actual_game_server=False,synthetic_authority=True,npc_draws=result,checks=['historical actual resource38/963 identities retained','normal merged npc asset namespace','both original atlases loaded','normal renderer returns true for both, no temporary marker fallback','normal labels show original NPC names'],limits=['Historical state replay, not new live login or server/NPC service test','Original finite pixels verified separately; Windows phase/color still pending'])
 p.locator('.stage').screenshot(path=str(out/'map003-original-npcs.png'))
raise SystemExit(run_page('var/t1014-browser01','t1014-browser',('var/t1014_normal_page.py',history,'tools/build_npc_assets.py'),verify))
