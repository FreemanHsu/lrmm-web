"""Synthetic service. Never send a payment or read an account."""
from argparse import ArgumentParser
from offline_page import run_page
from test_world_shell_offline import VIEWPORTS, seed
from experience_controls import front, SOURCE


def verify(page, out, report):
    seed(page)
    front(page, 'pet-revive-panel')
    page.evaluate("""()=>{
      const live=worldPreview.live;
      const world={map:'057',entities:{'5:7':{key:'5:7',id:7,kind:5,resource:28,cell:[119,108]}},
        player:{hp:16,max_hp:16,gold:5000},pets_snapshot_complete:true,skills_snapshot_complete:true,
        pets:{},inventory:{pocket:{},equipment:{}},drops:{},pickup_pending:{},combat:{target:null}};
      const service={service:'pet_revive',npc:7,resource:28,mode:0,tax_ratio_raw:100,revision:1,request_id:'synthetic'};
      const quotes=[];
      for(let slot=0;slot<20;slot++){
        const level=slot===19?1:slot<5?slot+2:9;
        const pet={storage:1,slot,generation:slot+1,variant:1,stats_current:true,level,equipment_slots:0,
          resource:slot===19?488:208,name:slot===19?'红蝙蝠龙':'测试核心',hp:18,max_hp:18,
          projection_revision:0,origin:{record_hex:'00'.repeat(120),raw_hash:'synthetic'}};
        world.pets['1:'+slot]=pet;
        if(level<7)quotes.push({pocket_slot:slot,source_generation:pet.generation,level,
          fee:[null,1,5,15,32,55,88][level],price_profile:'offline',affordable:true});
      }
      petReviveUI.sync({epoch:live.epoch,world,pet_revive_capabilities:{28:{open:true,map:'057',name:'恢复宠物'}},
        pet_revive_service:{service,quotes,bulk_quote:null,uncertain:false,pending:null},pet_revive_operation:null});
    }""")
    for width, height in VIEWPORTS:
        page.set_viewport_size(dict(width=width, height=height))
        select = page.locator('#pet-revive-source')
        assert select.locator('option[value="5"]').is_disabled()
        assert page.locator('#pet-revive-costs li').count() == 20
        select.select_option('19')
        note = page.locator('#pet-revive-preview')
        assert '红蝙蝠龙' in note.inner_text() and '复活费用 1 GP' in note.inner_text()
        confirm = page.locator('#pet-revive-confirm')
        confirm.hover()
        confirm.click(trial=True)
        cancel = page.locator('#pet-revive-cancel')
        cancel.click(trial=True)
        assert page.evaluate("""()=>!scrollY&&document.documentElement.scrollHeight<=innerHeight&&
          ['preview','cancel','confirm'].every(id=>{
            const b=document.getElementById('pet-revive-'+id),r=b.getBoundingClientRect();
            return b.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2));
          })""")
        page.screenshot(path=out/f'preview-{width}.png')
        cancel.click()
        assert confirm.is_disabled() and '未发送' in page.locator('#pet-revive-payment-status').inner_text()
        report['checks'].append(f'{width}x{height} full pocket, unavailable 9, last slot, hover and cancel')
    report.update(synthetic=True, live=False)


if __name__ == '__main__':
    parser = ArgumentParser()
    parser.add_argument('--output', required=True)
    raise SystemExit(run_page(parser.parse_args().output, 'low-revive-', (__file__, SOURCE,
        'tests/browser/test_world_shell_offline.py', 'docs/evidence/t716-pet-heal-actual02/report.json'), verify))
