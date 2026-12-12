"""Normal Chrome, original 1707 audio, synthetic notifications, no game access."""
import argparse
import gzip
import json

from offline_page import ROOT, run_page
from test_world_map_offline import HISTORY, SYNC
from experience_controls import close, front, SOURCE

# Observe native media events without replacing play(), synthesizing an audio
# signal or using a browser autoplay bypass. Timings start at local dispatch.
SETUP = """()=>{
 const live=worldPreview.live;
 live.lastId=__mapSeed.last_event_id;
 window.observed=[];
 window.cue=async event=>{
   const id=live.lastId+1;
   window.currentCue={id,kind:event.type,at:performance.now()};
   await live.event({epoch:live.epoch,id,...event});
 };
 const factory=battleFeedback.audioFactory;
 battleFeedback.audioFactory=url=>{
   const a=factory(url),r={url,...currentCue};
   observed.push(r);
   for(const type of ['loadeddata','playing','ended'])a.addEventListener(type,()=>{
     r[type]=performance.now()-r.at;
     r.duration=a.duration;r.time=a.currentTime;r.rate=a.playbackRate;
   });
   return a;
 };
 window.selfKey='3:'+gameplay.world.player.entity_id;
 window.pickup=actor=>cue({type:'pickup',drop_id:42,drop_kind:0,actor});
 window.death=key=>cue({type:'entity_state',key,status:1,cell:[1,2]});
 window.npcFlow=dialog=>cue({type:'npc_session',result:null,state:{dialog,pending:null,uncertain:false}});
 const npc=Object.values(gameplay.world.entities).find(n=>n.kind===5);
 window.dialogue={npc:npc.id,resource:npc.resource,revision:1,request_id:'offline-dialogue',
   text:'离线测试',options:[],text_encoding_valid:true};
}"""


def verify(page, out, report):
    report.update(synthetic_events=True, actual_media_decode=True, limits=[
        'Historical 057 shape with synthetic events only. No game, original Windows playback or microphone.',
        'Measurements use local event dispatch and HTMLMediaElement playing/ended, not hardware latency.',
        'The loop boundary is reached by seeking close to the end of the original MP3 at normal rate.'])

    def check(expression, description):
        assert page.evaluate(expression), description
        report['checks'].append(description)

    seed = next(s['state'] for s in json.loads(gzip.decompress((ROOT / HISTORY).read_bytes()))['steps']
                if s['step'] == 'fresh_entry')
    seed['world']['player']['name'] = 'OFFLINE SOUND'
    page.evaluate(SYNC, seed)
    page.evaluate(SETUP)
    page.evaluate('pickup(selfKey)')
    front(page, 'system-panel')
    page.locator('#sound-enabled').check()
    check('!observed.length', 'muted pickup cannot replay on enabling')
    page.locator('#bgm-loop').check()
    page.locator('#bgm-enabled').check()
    page.wait_for_function('mapBGMUI.mode==="playing" && mapBGMUI.record.audio.currentTime>.15')
    check('mapBGMUI.record.audio.loop && localStorage.getItem("lrmm.bgm.loop")==="true"',
          'loop enabled before first playback, independent of sound')
    page.evaluate("""()=>{window.bgm=mapBGMUI.record.audio;bgm.currentTime=bgm.duration-.4}""")
    page.wait_for_function('bgm.currentTime<2 && !bgm.seeking && !bgm.paused && bgm.currentTime>.1')
    check('bgm===mapBGMUI.record.audio && !bgm.ended && bgm.playbackRate===1',
          'original MP3 restarts in the same native element at the loop boundary')
    page.locator('#bgm-loop').uncheck()
    check('bgm===mapBGMUI.record.audio && !bgm.loop && !bgm.paused',
          'changing loop mode in flight does not replace or pause active playback')
    page.locator('#bgm-loop').check()
    page.locator('#bgm-enabled').uncheck()
    check('!mapBGMUI.record && bgm.paused && !bgm.getAttribute("src") && battleFeedback.soundEnabled',
          'music toggle releases the looping resource without muting effects')
    close(page, 'system-panel')

    # Only the genuine local dialog-close button hides an active conversation.
    front(page, 'npc-panel')
    page.evaluate('npcFlow(dialogue)')
    page.evaluate("""()=>{
      const live=worldPreview.live;
      window.oldPost=live.post;
      live.post=async(path,body)=>{
        if(path!=='/api/npc/close'||body.request_id!==dialogue.request_id)throw Error('unexpected request');
        await npcFlow(null);
        return {closed:true};
      };
    }""")
    page.locator('#npc-close').click()
    page.wait_for_function('observed[0]?.ended>0')
    check('observed.length===1 && observed[0].url==="field-audio/0016.wav" && !npcUI.flow.dialog',
          'visible NPC close, after the local close event only')
    page.evaluate('worldPreview.live.post=oldPost; npcFlow(null)')
    close(page, 'npc-panel')
    page.evaluate("pickup('3:8190')")
    page.evaluate("death('4:123')")
    check('observed.length===1', 'duplicate close, unrelated pickup and monster death have no owner cue')
    page.evaluate('pickup(selfKey)')
    page.wait_for_function('observed[1]?.ended>0')
    page.evaluate("worldPreview.live.event({type:'pickup',id:worldPreview.live.lastId,epoch:worldPreview.live.epoch,actor:selfKey,drop_id:42})")
    check('observed.length===2 && observed[1].url==="field-audio/0031.wav"',
          'own pickup sound once, unaffected by duplicate transport event')
    page.evaluate('death(selfKey)')
    page.evaluate('death(selfKey)')
    page.wait_for_function('observed[2]?.ended>0')
    check('observed.length===3 && observed[2].url==="field-audio/0053.wav" && !battleFeedback.sounds.size',
          'own state 1 plays once through repeated death notifications')
    rows = report['media'] = page.evaluate('observed')
    for row, frames in zip(rows, (5424, 8736, 34549), strict=True):
        assert 0 <= row['loadeddata'] <= row['playing'] < row['ended'], row
        assert row['rate'] == 1 and abs(row['duration'] - frames / 22050) < .001, row
        assert abs(row['time'] - row['duration']) < .01, row
    report['checks'].append('normal-rate load, playing, natural end, exact original PCM duration')
    seed['last_event_id'] = page.evaluate('worldPreview.live.lastId')
    page.evaluate(SYNC, seed)
    check('!battleFeedback.sounds.size && observed.length===3 && !mapBGMUI.record',
          'world snapshot has no event replay or stale track')
    page.evaluate("""()=>{
      window.oldAudio=mapBGMUI;window.dispatchEvent(new Event('pagehide'));
      worldPreview.live.refresh=()=>{};
      window.dispatchEvent(new PageTransitionEvent('pageshow',{persisted:true}));
    }""")
    check('oldAudio.destroyed && oldAudio!==mapBGMUI && mapBGMUI.loop && !mapBGMUI.enabled && !mapBGMUI.record && !battleFeedback.context',
          'restored preferences never revive a prior action or off track')
    page.evaluate('window.dispatchEvent(new Event("pagehide"))')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    raise SystemExit(run_page(args.output, 'field-audio-browser-',
                             ('tests/browser/test_field_audio_offline.py', 'tests/browser/test_world_map_offline.py',
                              'tools/build_field_audio.py', SOURCE, HISTORY), verify))
