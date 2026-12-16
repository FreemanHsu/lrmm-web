"""Replay the relative 8BB ordering on a synthetic owner, using the real UI and local pack."""
from argparse import ArgumentParser
import json
from offline_page import ROOT, run_page
from test_fireball_offline import SETUP
from test_area_heal_presentation_offline import HISTORY
from test_world_shell_offline import VIEWPORTS


def verify(page, out, report):
    data = json.loads((ROOT/HISTORY).read_text())
    state = next(x['state'] for x in data['steps'] if x['step'] == 'before_cast')
    page.evaluate(SETUP, state)
    report.update(synthetic=True, player_time_seconds=0)
    for i, (width, height) in enumerate(VIEWPORTS):
        page.set_viewport_size(dict(width=width, height=height))
        page.evaluate("""async()=>{
          const s=__fireState,w=s.world;s.epoch++;w.map_collision.epoch=s.epoch;w.skill_effects.epoch=s.epoch;
          s.area_heal_capability={skill:12,level:1,target:'own_area_center',mp_cost:70,max_distance:8,
            target_range:4,cooldown_ms:6000,duration_ms:0};
          w.skills=[{skill:12,level:1,allocated_sp:15}];w.player.stats[11]=70;
          w.player.stats[10]=w.player.hp=w.player.max_hp;
          w.skill_operation=null;await __seedFire();window.__calls=[];window.__reads=0;
          areaHealPresentation.setSoundEnabled(false);
          document.querySelector('#skills-panel div[style]').textContent='离线回放 · 群疗扣魔与名单分步到达';
        }""")
        if page.locator('#skills-panel').is_hidden():
            page.locator('#skills-toggle').click()
        page.locator('#area-heal-target').select_option('3')
        page.locator('#area-heal-select').click()
        page.locator('#area-heal-confirm').click()
        page.evaluate("""async first=>{
          const r=__calls[0],b=r.body,w=worldPreview.liveWorld,p=w.player;
          const op={kind:'area_heal',skill:12,level:1,epoch:b.epoch,request_id:b.request_id,target:b.target,
           expected:{mp:70,cost:70},status:'pending',mp_observed:false,area_observed:false,results:[],started_ms:100};
          const signal=o=>__fireEvent({type:'skill_operation',operation:structuredClone(o)});
          if(first){r.resolve(structuredClone(op));await Promise.resolve()}
          await signal(op);await signal(op);
          await __fireEvent({type:'vitals',actor_kind:3,index:10,value:p.hp});
          await signal(op);
          await __fireEvent({type:'vitals',actor_kind:3,index:11,value:0});
          await signal({...op,mp_observed:true});
          if(!first){r.resolve(structuredClone(op));await Promise.resolve()}
          if(__reads||!areaHealUI.busy||areaHealPresentation.instances.length)throw Error('Interrupted stream');
          const done={...op,status:'confirmed',mp_observed:true,area_observed:true,raw_result:1,
           results:[{kind:3,id:p.entity_id,raw_result:1,value:81,hp_observed:true,target:b.target}]};
          await signal(done);await signal(done);
          worldPreview.render()
        }""", i % 2 == 0)
        check = page.evaluate("""()=>({calls:__calls.length,reads:__reads,active:areaHealPresentation.instances.length,
          seen:areaHealPresentation.seen.size,effects:areaHealPresentation.instances[0]?.effects.length,
          busy:areaHealUI.busy,mp:worldPreview.liveWorld.player.stats[11],status:areaHealUI.operation.status})""")
        assert check == dict(calls=1, reads=0, active=1, seen=1, effects=2, busy=False, mp=0, status='confirmed'), check
        page.screenshot(path=out/f'owner-{width}.png')
        report['checks'].append(dict(viewport=[width,height], http_first=i%2 == 0, **check))


if __name__ == '__main__':
    parser = ArgumentParser()
    parser.add_argument('--output', required=True)
    raise SystemExit(run_page(parser.parse_args().output, 'area-stream-', (__file__, HISTORY,
        'tests/browser/test_area_heal_presentation_offline.py', 'tests/browser/test_world_shell_offline.py',
        'tests/browser/test_fireball_offline.py'), verify))
