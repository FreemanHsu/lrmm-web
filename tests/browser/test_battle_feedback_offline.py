"""Normal page feedback, synthetic notifications, original WAV decode; no game."""
import argparse,gzip,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'tests/browser'))
from offline_page import run_page
from test_world_map_offline import SYNC
HISTORY='docs/evidence/t1593-ordinary-pair-partial/var__t1593-pair01__report.json.gz'
def verify(page,out,report):
 report.update(synthetic_events=True,actual_media_decode=True,limits=['907 historical state shape only; 92/5F/6E notifications are synthetic, never recovered907 payloads.','Original WAV decode/playback is a browser check, not game sound occurrence or Windows listening proof.'])
 def check(js,label):
  assert page.evaluate(js),label;report['checks'].append(label)
 seed=next(x['state']for x in json.loads(gzip.decompress((ROOT/HISTORY).read_bytes()))['steps']if x['step']=='fresh_entry')
 seed['world']['player']['name']='OFFLINE FEEDBACK';seed['world']['pets']['0:0']['name']='离线测试宠'
 page.evaluate(SYNC,seed)
 page.evaluate('''()=>{window.__feedbackId=Math.max(worldPreview.live.lastId,__mapSeed.last_event_id)+1;window.__sendFeedback=feedback=>worldPreview.live.event({type:'battle_feedback',id:++__feedbackId,epoch:__mapSeed.epoch,entry_generation:__mapSeed.entry_generation,feedback});window.__feedbackSounds=[];const factory=battleFeedback.audioFactory;battleFeedback.audioFactory=url=>{const a=factory(url);__feedbackSounds.push(a);return a}}''')
 page.evaluate("__sendFeedback({kind:'pet_level_limit',active_slot:0,resource:543,generation:1,name:'离线测试宠'})")
 check("document.querySelector('#battle-status').textContent.includes('宠物「离线测试宠」已达到当前等级上限。')",'normal current pet message appears in battle status')
 page.locator('[data-panel-target="command-panel"]').click()
 page.locator('#battle-status').screenshot(path=str(out/'pet-level-limit.png'))
 page.locator('[data-panel-close="command-panel"]').click()
 page.locator('[data-panel-target="system-panel"]').click()
 page.evaluate("__sendFeedback({kind:'drop_sound',item_result:1,core_result:1})")
 check('__feedbackSounds.length===0','normal SFX default muted consumes notification')
 page.locator('#sound-enabled').check()
 check('__feedbackSounds.length===0','enabling does not replay prior notification')
 page.evaluate("__sendFeedback({kind:'drop_sound',item_result:1,core_result:1})")
 page.wait_for_function('__feedbackSounds.length===2 && __feedbackSounds.every(a=>a.currentTime>.1 && a.readyState>=2)')
 check("__feedbackSounds[0].src.endsWith('/0159.wav') && __feedbackSounds[1].src.endsWith('/0051.wav') && Math.abs(__feedbackSounds[0].duration-.667346939)<.01 && Math.abs(__feedbackSounds[1].duration-2.612244898)<.01 && __feedbackSounds.every(a=>a.volume===.5&&!a.loop)",'both original WAVs decode and advance at normal rate with exact159 then51 selection')
 page.wait_for_function('battleFeedback.sounds.size===0 && __feedbackSounds.every(a=>a.ended)')
 check('true','both original sounds finish naturally; no clipping or looping')
 page.evaluate("__sendFeedback({kind:'drop_sound',item_result:2,core_result:255})")
 check('__feedbackSounds.length===2','non1 return bytes do not select sounds')
 page.evaluate("worldPreview.live.event({type:'battle_feedback',id:++__feedbackId,epoch:__mapSeed.epoch,entry_generation:__mapSeed.entry_generation+1,feedback:{kind:'drop_sound',item_result:1,core_result:1}})")
 check('__feedbackSounds.length===2','other entry cannot play on normal transport')
 page.locator('#sound-volume').fill('0.2');page.locator('#sound-volume').dispatch_event('input')
 page.evaluate("__sendFeedback({kind:'drop_sound',item_result:0,core_result:1})")
 page.wait_for_function('__feedbackSounds.length===3 && __feedbackSounds[2].currentTime>.1')
 check('__feedbackSounds[2].volume===.2','existing SFX volume controls current notification')
 page.locator('#sound-enabled').uncheck()
 check('__feedbackSounds[2].paused && battleFeedback.sounds.size===0','normal mute immediately stops active sound')
 page.locator('#sound-enabled').check()
 page.evaluate("__sendFeedback({kind:'drop_sound',item_result:0,core_result:1});window.__oldFeedback=battleFeedback;window.dispatchEvent(new Event('pagehide'))")
 check('__oldFeedback.destroyed && __oldFeedback.sounds.size===0 && __feedbackSounds[3].paused','pagehide destroys active and pending lifecycle')
 page.evaluate('window.__refreshCount=0;window.__originalRefresh=worldPreview.live.refresh;worldPreview.live.refresh=()=>{__refreshCount++};window.dispatchEvent(new PageTransitionEvent("pageshow",{persisted:true}))')
 check('battleFeedback!==__oldFeedback && !battleFeedback.destroyed && !battleFeedback.context && __refreshCount===1','BFCache reconstructs without stale world playback and refreshes only once')
 page.evaluate('()=>{worldPreview.live.refresh=__originalRefresh}')
 page.evaluate(SYNC,seed)
 if page.locator('#system-panel').is_visible():
  page.locator('[data-panel-close="system-panel"]').click()
 if page.locator('#minimap-panel').is_visible():
  page.locator('#minimap-toggle').click()
 page.set_viewport_size({'width':390,'height':844})
 page.locator('[data-panel-target="command-panel"]').click()
 page.evaluate("__sendFeedback({kind:'pet_level_limit',active_slot:0,resource:543,generation:1,name:'离线测试宠'})")
 page.locator('#battle-status').screenshot(path=str(out/'pet-level-limit-mobile.png'))
 check("document.querySelector('#battle-status').textContent.includes('离线测试宠')",'current pet notice survives normal narrow layout')
 page.evaluate('''async()=>{
  const live=worldPreview.live, factory=battleFeedback.audioFactory;
  window.__petDeathAudio=[];
  battleFeedback.audioFactory=url=>{const a=factory(url);__petDeathAudio.push(a);return a};
  const emit=e=>live.event({epoch:live.epoch,id:++__feedbackId,...e});
  const key='0:'+gameplay.world.player.entity_id;
  for(let i=0;i<2;i++){
   const pets=structuredClone(gameplay.world.pets),pet=pets['0:0'];
   pet.status=pet.variant=1;pet.hp=pet.stats[10]=0;
   pet.projection_revision++;pet.provenance='state';
   await emit({type:'owner_pets',revision:live.ownerRevision+1,pets,opcode:0x6e,
    actors_added:[],actors_removed:[],pending_cancelled_slots:[]});
   await emit({type:'entity_state',key,status:1,cell:live.motion.get(1).cell});
  }
 }''')
 page.wait_for_function('__petDeathAudio[0]?.ended')
 check("__petDeathAudio.length===1 && __petDeathAudio[0].src.endsWith('/0053.wav') && !battleFeedback.sounds.size",
       'same active pet generation, two matching state projections, one actual 53 playback')
 page.evaluate('window.dispatchEvent(new Event("pagehide"))')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--output',required=True);a=p.parse_args()
 raise SystemExit(run_page(a.output,'t1600-feedback-browser-',('tests/browser/test_battle_feedback_offline.py','tests/browser/test_world_map_offline.py',HISTORY),verify))
