"""Route music controls and real MP3 decode, with synthetic map state only."""
import argparse,gzip,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'tests/browser'))
from offline_page import run_page
from test_world_map_offline import HISTORY,SYNC

def verify(page,out,report):
 report.update(synthetic_events=True,actual_media_decode=True,limits=['Map state is a historical shape with a synthetic name; no live game/API or Windows sample.','Real MP3 decodes and advances at normal speed, then plays to its natural end at test-only16x; not original timing, listening or gapless proof.','One pass and explicit replay only; exact original Miles loop-count behavior remains unknown.','Autoplay rejection/media error and BFCache events below are controlled browser probes, not OS failures.'])
 def check(js,label):
  assert page.evaluate(js),label;report['checks'].append(label)
 page.wait_for_function('!!window.mapBGMUI')
 check('!mapBGMUI.enabled && mapBGMUI.volume===65 && !mapBGMUI.record','normal independent music defaults off')
 page.locator('#bgm-enabled').check()
 page.wait_for_function('mapBGMUI.mode==="playing" && mapBGMUI.record.audio.currentTime>.1')
 check("mapBGMUI.record.audio.getAttribute('src')==='map-bgm/6.mp3'",'server screen starts the pinned selection track after opt-in')
 page.evaluate("""async()=>{
  const l=worldPreview.live;window.serverAudio=mapBGMUI.record.audio;
  for(const phase of ['login','characters','selecting'])await l.event({type:'phase',phase,id:l.lastId+1,epoch:l.epoch});
 }""")
 page.wait_for_function('mapBGMUI.mode==="playing" && mapBGMUI.record.audio.currentTime>.1')
 check("serverAudio.paused && !serverAudio.getAttribute('src') && mapBGMUI.record.audio.getAttribute('src')==='map-bgm/0.mp3'",'character track zero replaces the server track and advances')
 page.evaluate("""async()=>{
  const l=worldPreview.live;window.characterAudio=mapBGMUI.record.audio;
  await l.event({type:'phase',phase:'entering',epoch:l.epoch,id:l.lastId+1});
 }""")
 check("characterAudio.paused && !characterAudio.getAttribute('src') && !mapBGMUI.record",'waiting for world releases the previous track')
 seed=next(x['state']for x in json.loads(gzip.decompress((ROOT/HISTORY).read_bytes()))['steps']if x['step']=='fresh_entry');seed=json.loads(json.dumps(seed));seed['world']['player']['name']='OFFLINE MUSIC'
 page.evaluate(SYNC,seed)
 page.locator('[data-panel-target="system-panel"]').click()
 page.locator('#bgm-enabled').check()
 page.wait_for_function('mapBGMUI.mode==="playing" && mapBGMUI.record.audio.currentTime>.2')
 check('!mapBGMUI.record.audio.loop && mapBGMUI.record.audio.duration>79 && mapBGMUI.record.audio.duration<81 && mapBGMUI.record.audio.readyState>=2','original local MP3 really decodes and advances; no loop')
 page.evaluate('window.__musicAudio=mapBGMUI.record.audio;window.__musicTime=__musicAudio.currentTime')
 page.evaluate(SYNC,seed)
 check('mapBGMUI.record.audio===__musicAudio && __musicAudio.currentTime>=__musicTime','same current snapshot does not reopen or restart track')
 page.locator('#bgm-volume').fill('26');page.locator('#bgm-volume').dispatch_event('input')
 check('Math.abs(__musicAudio.volume-.2)<1e-9 && !document.querySelector("#sound-enabled").checked && document.querySelector("#sound-volume").value==="0.5" && localStorage.getItem("lrmm.bgm.volume")==="26"','music volume uses independent setting and preserves sound effects')
 page.locator('#bgm-controls').screenshot(path=str(out/'music-playing.png'))
 page.evaluate('__musicAudio.playbackRate=16')
 try:page.wait_for_function('mapBGMUI.mode===\"ended\"')
 except Exception:
  report['media_end_diagnostic']=page.evaluate("(()=>{const a=__musicAudio;return {mode:mapBGMUI.mode,current:mapBGMUI.record?.audio===a,time:a.currentTime,duration:a.duration,ended:a.ended,paused:a.paused,ready:a.readyState,network:a.networkState,seeking:a.seeking,error:a.error?.code,src:a.getAttribute('src'),buffered:Array.from({length:a.buffered.length},(_,i)=>[a.buffered.start(i),a.buffered.end(i)])}})()")
  raise
 check('mapBGMUI.record===null && !document.querySelector("#bgm-replay").disabled','real media natural end at test-only16x offers manual replay')
 page.evaluate(SYNC,seed)
 check('mapBGMUI.mode==="ended" && mapBGMUI.record===null','state sync does not replay ended music')
 page.locator('#bgm-replay').click();page.wait_for_function('mapBGMUI.mode==="playing"')
 check('mapBGMUI.record.audio!==__musicAudio && mapBGMUI.record.audio.currentTime<5','normal replay starts a new audio instance')
 page.evaluate('window.__secondMusic=mapBGMUI.record.audio;worldPreview.switchMap("111")')
 check('mapBGMUI.context===null && mapBGMUI.record===null && __secondMusic.paused && !__secondMusic.getAttribute("src")','normal map loading releases old audio immediately')
 other=json.loads(json.dumps(seed));other['epoch']+=1;other['entry_generation']+=1;other['map']=other['world']['map']='111';other['world']['owner_motion_eligibility'].update(epoch=other['epoch'],entry_generation=other['entry_generation'])
 page.evaluate(SYNC,other)
 page.wait_for_function('mapBGMUI.mode==="playing" && mapBGMUI.record.audio.currentTime>.1')
 check("mapBGMUI.record.audio.getAttribute('src')==='map-bgm/8.mp3'",'111 snowy map advances in actual media')
 page.evaluate("""s=>{
  const x=structuredClone(s);x.map=x.world.map='999';
  mapBGMUI.sync(x,worldPreview.live.generation);
 }""",other)
 check('mapBGMUI.record===null && document.querySelector("#bgm-replay").disabled','unsupported current map has no substituted track')
 page.evaluate('(s)=>mapBGMUI.sync(s,worldPreview.live.generation)',seed)
 check('mapBGMUI.record===null','late old057 cannot restart music in newer map')
 future=json.loads(json.dumps(seed));future['epoch']+=2;future['entry_generation']+=2;future['world']['owner_motion_eligibility'].update(epoch=future['epoch'],entry_generation=future['entry_generation'])
 page.evaluate('''()=>{window.__originalMusicFactory=mapBGMUI.audioFactory;mapBGMUI.audioFactory=()=>{const a=new Audio();a.play=()=>Promise.reject(new DOMException('controlled','NotAllowedError'));return a}}''')
 page.evaluate(SYNC,future);page.wait_for_function('mapBGMUI.mode==="blocked"')
 check('!document.querySelector("#bgm-replay").disabled && mapBGMUI.record===null','controlled autoplay rejection stays visible with explicit retry')
 page.evaluate('()=>{mapBGMUI.audioFactory=__originalMusicFactory}');page.locator('#bgm-replay').click();page.wait_for_function('mapBGMUI.mode==="playing"')
 page.evaluate('mapBGMUI.record.audio.dispatchEvent(new Event("error"))')
 check('mapBGMUI.mode==="error" && mapBGMUI.record===null && !document.querySelector("#bgm-replay").disabled','controlled media error releases track and offers manual retry')
 page.locator('#bgm-replay').click();page.wait_for_function('mapBGMUI.mode==="playing"')
 page.set_viewport_size({'width':390,'height':844})
 page.wait_for_function('()=>{const r=document.querySelector("#system-panel").getBoundingClientRect();return r.width>0&&r.left>=0&&r.right<=innerWidth}')
 report['mobile_controls']=page.locator('#bgm-controls').bounding_box()
 check('(()=>{const r=document.querySelector("#bgm-controls").getBoundingClientRect();return r.left>=0&&r.right<=innerWidth})()','music controls fit narrow viewport')
 page.locator('#bgm-controls').screenshot(path=str(out/'music-mobile.png'))
 page.evaluate('window.__beforeHideMusic=mapBGMUI;window.dispatchEvent(new Event("pagehide"))')
 check('__beforeHideMusic.destroyed && __beforeHideMusic.record===null','normal pagehide destroys the audio lifecycle')
 page.evaluate('(s)=>mapBGMUI.sync(s,worldPreview.live.generation)',future)
 check('mapBGMUI.record===null','late sync after pagehide cannot recreate audio')
 page.evaluate('window.__refreshCount=0;window.__oldRefresh=worldPreview.live.refresh;worldPreview.live.refresh=()=>{__refreshCount++};window.dispatchEvent(new PageTransitionEvent("pageshow",{persisted:true}))')
 check('mapBGMUI!==__beforeHideMusic && !mapBGMUI.destroyed && mapBGMUI.record===null','controlled BFCache return rebuilds controls; no stale world autoplay')
 check('__refreshCount===1','existing BFCache handler refreshes once; music adds no second attach or login')
 page.evaluate('()=>{worldPreview.live.refresh=__oldRefresh}')
 page.evaluate(SYNC,future)
 page.wait_for_function('mapBGMUI.mode==="playing"')
 current=json.loads(json.dumps(future))
 for map_id,track in [('003',4),('006',4),('014',4),('017',4),('025',4),('002',4),('023',2),('059',3),('063',5),('130',1),('111',8),('112',8),('113',8),('114',8),('015',2),('060',9),('081',7),('084',7),('067',1)]:
  current['entry_generation']+=1
  current['map']=current['world']['map']=map_id
  current['world']['entry_generation']=current['entry_generation']
  current['world']['owner_motion_eligibility']['entry_generation']=current['entry_generation']
  page.evaluate('window.__lastAudio=mapBGMUI.record.audio;window.__lastTime=__lastAudio.currentTime')
  page.evaluate('async id=>{ if(Frontier.has(id)) await Frontier.load(id) }',map_id)
  page.evaluate(SYNC,current)
  page.wait_for_function('mapBGMUI.mode==="playing" && mapBGMUI.record.audio.currentTime>.1')
  assert page.evaluate("""id=>{
    const a=mapBGMUI.record.audio,src='map-bgm/'+id+'.mp3';
    return a.readyState>=2&&a.getAttribute('src')===src&&Math.abs(a.volume-.2)<1e-9&&!a.loop&&
      (a===__lastAudio ? a.currentTime>=__lastTime : __lastAudio.paused&&!__lastAudio.getAttribute('src'));
  }""",track)
  assert page.evaluate('mapBGMUI.record.audio===__lastAudio')==((track==4 and map_id!='003') or map_id in ('112','113','114','084'))
  report['checks'].append(f'{map_id} → original {track}.mp3 advances; previous track released or same session continues')
 page.locator('#bgm-enabled').uncheck()
 check('mapBGMUI.record===null && localStorage.getItem("lrmm.bgm.enabled")==="false"','normal toggle-off releases audio and persists only own setting')
 page.evaluate('window.dispatchEvent(new Event("pagehide"))')

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--output',required=True);a=p.parse_args()
 raise SystemExit(run_page(a.output,'t1492-bgm-browser-',('tests/browser/test_map_bgm_offline.py','tests/browser/test_world_map_offline.py',HISTORY),verify))
