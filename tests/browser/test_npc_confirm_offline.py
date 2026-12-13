"""Synthetic confirmations in native NPC window. Test clickability without a game connection."""
from argparse import ArgumentParser
from offline_page import run_page
from test_world_shell_offline import VIEWPORTS, seed
from experience_controls import front, SOURCE


def verify(page, out, report):
    seed(page)
    front(page, 'npc-panel')
    page.set_default_timeout(2600)
    page.evaluate("""()=>{
      const live={epoch:5,entryGeneration:8,generation:3,ready:true,
       motion:new Map([[0,{position_valid:true,cell:[134,89],target:[134,89]}]])};
      const view={live,$:id=>document.getElementById(id),render:()=>npcUI.paint(),fareGate:()=>'',professionGate:()=>''};
      window.fareUI=new FareUI(view);window.professionUI=new ProfessionUI(view);
      window.offerTest=mode=>{
        const fee=mode==='fare',intro=mode==='intro',finn=mode==='finn';
        const key='5:6',resource=fee?281:finn?322:265,choice=fee?5:intro?150:finn?92:151;
        const item=(slot,item,count=1)=>({slot,item,count,option:0,option_level:0,duration:0,synergy:0,synergy_level:0});
        const npc={id:6,key,kind:5,cell:fee?[133,89]:[88,131],resource,entry_generation:29};
        const text=fee?'传送需要收取 500 GP。':'请核对交付的物品。';
        const options=[{id:choice,text:fee?'传送至 马吉利塔':intro?'我不想要这个宠物蛋':finn?'是。我收集全了':'谢谢。',text_encoding_valid:true}];
        const dialog={resource,npc:6,request_id:'offer',revision:3,text,text_encoding_valid:true,options,
         items:[{id:0,text,text_encoding_valid:true},...options]};
        const ring=item(8,170),gold=104355602;
        const world={map:fee?'111':'057',entities:{[key]:npc},quests_snapshot_complete:true,quests:{120:2,121:1},
          player:{name:'离线',type:1,hp:62,entity_id:1,level:30,gold},pets:{},pets_snapshot_complete:true,
          skills_snapshot_complete:true,inventory:{pocket:fee?{8:ring}:{7:item(7,4427),9:item(9,4432,10)}}};
        if(finn){
          npc.cell=[70,126];world.player.type=2;world.quests={126:2,127:1};
          world.inventory.pocket={7:item(7,4438),9:item(9,4444,5)};
        }
        const s={epoch:5,entry_generation:8,ready:true,world,npc_session:{dialog}};
        if(fee)s.fare_candidate={epoch:5,entry_generation:8,npc_key:key,resource,revision:3,choice,gold,
          price:500,ring_slot:8,ring,destination:'057',layer:253};
        else s.profession_candidate={epoch:5,npc_key:key,expected_resource:resource,revision:7,choice,quest:finn?127:121,
          action:intro?'read':'submit',menu_revision:3,write_enabled:true};
        npcUI.sync(s);fareUI.sync(s);professionUI.sync(s);npcUI.paint();
      };
    }""")
    for width,height in VIEWPORTS:
        page.set_viewport_size(dict(width=width,height=height))
        for mode in ('fare','intro','profession','finn'):
            prefix='fare' if mode=='fare' else 'profession'
            page.evaluate('mode=>offerTest(mode)', mode)
            option=page.locator('#npc-options button')
            hint=page.locator('#npc-route-hint')
            assert hint.is_visible()==(mode=='intro')
            if mode=='intro':
                assert '材料尚未提交' in hint.inner_text()
                assert hint.evaluate('h=>h.scrollHeight<=h.clientHeight')
                page.screenshot(path=out/f'hint-{width}.png')
            option.hover()
            option.click()
            cancel=page.locator('#'+prefix+'-cancel')
            confirm=page.locator('#'+prefix+'-confirm')
            confirm.click(trial=True)
            cancel.click(trial=True)
            assert page.evaluate("""()=>!scrollY&&document.documentElement.scrollHeight<=innerHeight&&
             ['confirm','cancel'].every(id=>{const b=document.querySelector('#'+
             (fareUI.draft?'fare':'profession')+'-'+id),r=b.getBoundingClientRect();
             return r.top>=0&&r.left>=0&&r.bottom<=innerHeight&&r.right<=innerWidth&&
              document.elementFromPoint(r.x+r.width/2,r.y+r.height/2)===b})""")
            page.screenshot(path=out/f'{mode}-{width}.png')
            cancel.click()
            assert not cancel.is_visible() and option.is_enabled()
            report['checks'].append(f'{width}x{height} {mode} hover, preview, hit-test, cancel')
    report.update(synthetic=True,live=False)


if __name__=='__main__':
    parser=ArgumentParser()
    parser.add_argument('--output',required=True)
    raise SystemExit(run_page(parser.parse_args().output,'npc-confirm-',(__file__,SOURCE,
        'tests/browser/test_world_shell_offline.py','docs/evidence/t716-pet-heal-actual02/report.json'),verify))
