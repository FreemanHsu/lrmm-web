"""Bound incoming misses on the normal combat panel, entirely offline."""
from argparse import ArgumentParser

from offline_page import run_page
from test_world_shell_offline import VIEWPORTS, seed


def verify(page, out, report):
    report.update(synthetic=True, player_time_seconds=0, limits=[
        'Synthetic effect updates and incoming attacks. No proof of an averted hit.'])
    seed(page)
    page.locator('[data-panel-target="command-panel"]').click()
    log = page.locator('#combat-log')
    page.evaluate("""()=>{
      const live=worldPreview.live, w=worldPreview.liveWorld, epoch=live.epoch;
      live.entryGeneration=17;
      const entity=w.player.entity_id, target='3:'+entity;
      const send=(type,data)=>live.event({type,id:live.lastId+1,epoch,...data});
      window.sampleMiss=async function(active,entry_generation=17){
        const effects=active?[{skill:1,effect:1}]:[];
        await send('skill_effects',{state:{epoch,kind:3,entity,complete:true,effects,
          known_absent:active?[]:[1]},delta:{kind:3,entity,action:active?0:1,effects:[{skill:1,effect:1}]}});
        await send('combat',{source:'4:23',target,source_entry_generation:900001,damage:0,extra:0,
          flags:0,opcode:124,incoming_miss:{entry_generation,evasion_observed:active}});
      };
    }""")
    before = page.evaluate('worldPreview.liveWorld.player.hp')
    for width, height in VIEWPORTS:
        page.set_viewport_size(dict(width=width, height=height))
        page.evaluate('sampleMiss(false)')
        page.evaluate('sampleMiss(true)')
        page.evaluate('sampleMiss(false)')
        page.evaluate('sampleMiss(true,16)')
        rows = log.inner_text().splitlines()[-4:]
        assert len(rows) == 4 and all(row.endswith(label) for row,label in zip(rows, [
            '普攻未命中', '普攻未命中（当时有回避术状态）', '普攻未命中', '未造成伤害'])), rows
        log.scroll_into_view_if_needed()
        assert log.evaluate('n=>n.scrollWidth<=n.clientWidth+1 && !window.scrollY')
        assert not page.evaluate('__offlineForbidden')
        assert page.evaluate('worldPreview.liveWorld.player.hp') == before
        log.screenshot(path=str(out/f'{width}x{height}-miss.png'))
        report['checks'].append(dict(width=width, height=height, attack_rows=len(rows), unchanged_hp=True))


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True)
    files = (__file__, 'tests/browser/test_world_shell_offline.py', 'docs/evidence/t716-pet-heal-actual02/report.json')
    raise SystemExit(run_page(parser.parse_args().output, 'evasion-log-', files, verify))
