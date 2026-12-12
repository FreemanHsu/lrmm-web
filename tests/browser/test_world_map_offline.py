"""Normal M map with original art and synthetic state; no game/API access."""
import argparse,gzip,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tests/browser'))
from offline_page import run_page
HISTORY='docs/evidence/t1444-completed7-actual01/report.json.gz'
SYNC="""async seed=>{const s=structuredClone(seed),d=MAP_WORLDS[s.map];
 s.world.map_collision={schema:1,status:'active',map:s.map,epoch:s.epoch,entry_generation:s.entry_generation,revision:0,
 profile:MapCollision.PROFILE,map_sha256:d.region_metadata.source_sha256['map/'+s.map+'.xmp'],width:d.width,height:d.height,
 flags_b64:d.flags_b64,metadata_b64:d.metadata_b64,initial_list_observed:false,complete:false,scope:MapCollision.SCOPE};
 await worldPreview.live.sync(s,worldPreview.live.generation);worldPreview.setPaused(true);worldPreview.render();window.__mapSeed=s;}"""
def verify(page,out,report):
 report.update(synthetic_events=True,historical_state_shape=True,original_assets=True,limits=[
  'No new game/SQL or Windows sample; actual876 is only the seed shape.',
  'Marker is a web adaptation of original map-region coordinates; missing original frame1 remains unresolved.'])
 def check(js,label):
  assert page.evaluate(js),label;report['checks'].append(label)
 page.wait_for_function('worldMapUI.imageReady')
 check('WORLD_MAP_ASSETS.width===800 && WORLD_MAP_ASSETS.height===600 && Object.keys(WORLD_MAP_ASSETS.maps).length===212 && WORLD_MAP_ASSETS.cursor.original_available===false','original Chinese et009 background and complete212 map index loaded; native cursor gap explicit')
 page.evaluate('worldPreview.setPaused(true)')
 page.locator('#entry-show-map').check()
 page.locator('#entry-show-map').blur()
 # Opening and closing while an old canvas pointer is held cancels that local gesture.
 page.evaluate('window.__beforeMapTarget=JSON.stringify(worldPreview.sim.player.target)')
 bounds=page.locator('#world').bounding_box()
 page.mouse.move(bounds['x']+bounds['width']/2,bounds['y']+bounds['height']/2);page.mouse.down()
 page.keyboard.press('m');page.keyboard.press('m');page.mouse.up()
 check('JSON.stringify(worldPreview.sim.player.target)===__beforeMapTarget','opening map cancels a held scene pointer; later release sends no move')
 page.keyboard.press('m')
 check('document.querySelector("#world-map-panel").matches(":modal") && document.querySelector("#world-map-marker").hidden','M opens actual modal; offline region stays unknown')
 page.evaluate('window.__beforeMapCell=JSON.stringify(worldPreview.sim.player.cell);window.__beforeSkillsHidden=document.querySelector("#skills-panel").hidden')
 page.locator('#world-map-position').click(position={'x':100,'y':100})
 page.keyboard.press('i');page.keyboard.press('u');page.keyboard.press('F1')
 check('JSON.stringify(worldPreview.sim.player.cell)===__beforeMapCell && document.querySelector("#skills-panel").hidden===__beforeSkillsHidden && document.querySelector("#bag-panel").hidden','image click and game shortcuts cannot reach background movement or panels')
 page.evaluate('document.querySelector("#character-login").focus()')
 check('document.querySelector("#world-map-panel").contains(document.activeElement)','native modal keeps focus out of background')
 page.keyboard.press('m')
 check('!document.querySelector("#world-map-panel").open && document.querySelector("#world-map-panel").hidden && document.activeElement.id==="world-map-toggle"','second M closes and restores button focus')
 page.evaluate('''()=>{const input=document.createElement('input');input.id='map-shortcut-input';document.body.append(input);input.focus()}''')
 page.keyboard.press('m')
 check('!document.querySelector("#world-map-panel").open && document.querySelector("#map-shortcut-input").value==="m"','typing M in input is isolated from map shortcut')
 page.evaluate('document.querySelector("#map-shortcut-input").remove()')
 page.locator('#entry-show-map').uncheck()
 actual=json.loads(gzip.decompress((ROOT/HISTORY).read_bytes()))
 seed=next(x['state']for x in actual['steps']if x['step']=='fresh_entry')
 seed=json.loads(json.dumps(seed));seed['world']['player']['name']='OFFLINE MAP'
 page.evaluate(SYNC,seed)
 page.locator('#world-map-toggle').click()
 check('!worldMapUI.marker.hidden && worldMapUI.marker.style.left==="57.625%" && Math.abs(parseFloat(worldMapUI.marker.style.top)-565/600*100)<.001 && worldMapUI.name.textContent.includes("057")','normal hydrate places057 at original SCT region461,565')
 page.locator('#world-map-panel').screenshot(path=str(out/'world-map-057-offline.png'))
 # Switch through the real normal-page lifecycle; snapshots are synthetic.
 page.evaluate('worldPreview.switchMap("111")')
 check('worldMapUI.marker.hidden','map loading clears old region immediately')
 second=json.loads(json.dumps(seed));second['epoch']+=1;second['entry_generation']+=1
 second['map']=second['world']['map']='111'
 second['world']['owner_motion_eligibility']['epoch']=second['epoch']
 second['world']['owner_motion_eligibility']['entry_generation']=second['entry_generation']
 page.evaluate(SYNC,second)
 check('!worldMapUI.marker.hidden && worldMapUI.marker.style.left==="11.25%" && worldMapUI.marker.style.top==="42.5%" && worldMapUI.name.textContent.includes("111")','new entry111 uses original90,255; no player-cell inference')
 page.evaluate('(s)=>worldMapUI.sync(s,worldPreview.live.generation)',seed)
 check('!worldMapUI.marker.hidden && worldMapUI.name.textContent.includes("111")','late older snapshot cannot replace or clear current region')
 page.set_viewport_size({'width':390,'height':844})
 check('(()=>{const p=document.querySelector("#world-map-panel").getBoundingClientRect(),r=worldMapUI.image.getBoundingClientRect();return p.left>=0&&p.right<=innerWidth&&Math.abs(r.width/r.height-4/3)<.01})()','narrow viewport contains modal and preserves original4:3 image')
 page.locator('#world-map-panel').screenshot(path=str(out/'world-map-111-mobile-offline.png'))
 page.keyboard.press('Escape')
 check('!document.querySelector("#world-map-panel").open && document.querySelector("#world-map-toggle").getAttribute("aria-expanded")==="false"','web Escape closes with correct toggle state')
 page.set_viewport_size({'width':1440,'height':1100})
 page.locator('#world-map-toggle').click()
 page.evaluate('''()=>{const s=structuredClone(__mapSeed);s.map=s.world.map='130';worldMapUI.sync(s,worldPreview.live.generation)}''')
 check('worldMapUI.marker.hidden && worldMapUI.name.textContent.includes("130") && worldMapUI.status.textContent.includes("暂无原区域标点")','original x0 row130 has no invented marker')
 page.evaluate('''()=>{const s=structuredClone(__mapSeed);s.map=s.world.map='999';worldMapUI.sync(s,worldPreview.live.generation)}''')
 check('worldMapUI.marker.hidden && worldMapUI.status.textContent.includes("没有此地图")','unknown map shows explicit absence without fallback point')
 page.evaluate('(s)=>worldMapUI.sync(s,worldPreview.live.generation)',second)
 page.evaluate('''async()=>{const l=worldPreview.live;await l.event({type:'phase',id:l.lastId+1,epoch:l.epoch+1,phase:'reconnecting'})}''')
 check('worldMapUI.marker.hidden && worldMapUI.context===null','normal reconnect clears current region')
 page.evaluate('worldMapUI.image.dispatchEvent(new Event("load"))')
 check('worldMapUI.marker.hidden','late image load cannot restore disconnected marker')
 page.locator('[data-panel-close="world-map-panel"]').click()
 check('document.querySelector("#world-map-panel").hidden','explicit normal close button works')
 page.evaluate('window.dispatchEvent(new Event("pagehide"))')
 check('worldMapUI.context===null && worldMapUI.marker.hidden','pagehide clears identity and marker')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--output',required=True);a=p.parse_args()
 raise SystemExit(run_page(a.output,'t1462-world-map-browser-',('tests/browser/test_world_map_offline.py',HISTORY),verify))
