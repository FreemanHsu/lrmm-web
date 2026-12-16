"""Simulated full pocket. No account, gateway, transfer or network POST."""
from argparse import ArgumentParser

from experience_controls import close, front, SOURCE
from offline_page import run_page
from test_storage_pet_offline import pet
from test_world_shell_offline import VIEWPORTS, seed


def verify(page, out, report):
    seed(page)
    front(page, 'storage-panel')
    pocket = {f'1:{i}': pet(1, i, 197 if i in (2, 6, 18) else 488, i + 1)
              for i in range(20)}
    page.evaluate("""pets=>{
      const epoch=worldPreview.live.epoch;
      const world={map:'057',entities:{'5:7':{key:'5:7',kind:5,id:7,resource:84,cell:[72,82]}},
        player:{entity_id:9,level:31,hp:21,gold:500},inventory:{pocket:{},equipment:{}},pets,
        pets_snapshot_complete:true,skills_snapshot_complete:true,quests_snapshot_complete:true,
        skills:{},skill_points:1,quests:{}};
      const storage_session={session_id:'synthetic',generation:1,npc_key:'5:7',resource:84,closed:false,
        pending:null,uncertain:false,state:{epoch,complete:true,revision:2,item_details:{},pet_details:{},
        catalog:{unowned:0,item_capacity:60,pet_capacity:60,stored_gold:100,items:{},pets:{}}}};
      const cap={open:true,map:'057',gold:true,max_gold:4200000000,pet_transfer:true,
        item_ids:[5904,5917,8115],pet_ids:[197,208,278,327,341]};
      storageUI.sync({epoch,world,storage_session,storage_capabilities:{84:cap}});
    }""", pocket)
    page.locator('#storage-tab-pets').click()
    for width, height in VIEWPORTS:
        page.set_viewport_size(dict(width=width, height=height))
        buttons = page.locator('[data-action="pet-deposit"]')
        assert buttons.count() == 20
        assert buttons.evaluate_all('bs=>bs.filter(b=>!b.disabled).map(b=>Number(b.dataset.slot))') == [2, 6, 18]
        for slot in (6, 18):
            button = page.locator(f'[data-action="pet-deposit"][data-slot="{slot}"]')
            button.hover()
            button.click()
            assert f'口袋槽 {slot} ·' in page.locator('#storage-confirm-text').inner_text()
            page.locator('#storage-confirm').click(trial=True)
            cancel = page.locator('#storage-cancel')
            cancel.click(trial=True)
            assert page.evaluate("""()=>!scrollY && document.documentElement.scrollHeight<=innerHeight &&
                ['confirm-text','confirm','cancel'].every(id=>{
                  const b=document.getElementById('storage-'+id),r=b.getBoundingClientRect();
                  return b.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2));
                })""")
            page.screenshot(path=out/f'slot-{slot}-{width}.png')
            cancel.click()
            assert page.locator('#storage-confirm').is_disabled()
        report['checks'].append(f'{width}x{height} 20 slots, 3 eligible, 2 previews cancelled')
    close(page, 'storage-panel')
    front(page, 'pets-panel')
    page.evaluate("""()=>{
      const w=gameplay.world;
      const base={storage:1,resource:488,name:'红蝙蝠龙',level:3,hp:22,max_hp:22,
        stats:[...Array(10).fill(1),22,14,22,14],stats_current:true,variant:0,
        equipment_slots:0,experience:'100',base_experience:'54',next_experience:'139'};
      w.pets={};
      for(let i=0;i<20;i++)w.pets['1:'+i]={...base,slot:i,generation:i+1};
      for(let i=0;i<3;i++)w.pets['0:'+i]={...base,storage:0,slot:i,generation:i+21};
      w.pets_snapshot_complete=true;
      petUI.sync({world:w});
    }""")
    for width, height in VIEWPORTS:
        page.set_viewport_size(dict(width=width, height=height))
        page.locator('#pet-pocket-grid [data-slot="19"]').click()
        care = page.locator('#pet-care')
        assert '仓库寄存' in care.inner_text() and care.locator('button').count() == 0
        care.scroll_into_view_if_needed()
        assert care.evaluate("""el=>!scrollY && el.clientWidth>=el.scrollWidth &&
          [...el.children].every(node=>{
            const r=node.getBoundingClientRect();
            return node.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2));
          })""")
        page.screenshot(path=out/f'full-{width}.png')
        report['checks'].append(f'{width}x{height} full party and pocket, no recall-first advice')
    report.update(synthetic=True, live=False)


if __name__ == '__main__':
    parser = ArgumentParser()
    parser.add_argument('--output', required=True)
    raise SystemExit(run_page(parser.parse_args().output, 'owl-storage-', (__file__, SOURCE,
        'tests/browser/test_storage_pet_offline.py', 'tests/browser/test_world_shell_offline.py',
        'docs/evidence/t716-pet-heal-actual02/report.json'), verify))
