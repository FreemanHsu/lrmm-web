"""Terminal NPC reply to walking preview. Synthetic Chrome, no transport or login."""
from argparse import ArgumentParser
from base64 import b64decode
import json
import sys

from experience_controls import front, SOURCE
from offline_page import ROOT, run_page
from test_skills_browser import snapshot
from test_world_shell_offline import VIEWPORTS


def setup(page, key, cell, rid, generation):
    data = json.loads((ROOT/'web/maps'/key/'world.json').read_text())
    state = snapshot()
    state.update(epoch=52+generation, entry_generation=generation, map=key)
    world = state['world']
    world.update(map=key, entities={}, map_collision=dict(
        schema=1, status='active', map=key, epoch=state['epoch'], entry_generation=generation,
        revision=0, map_sha256=data['region_metadata']['source_sha256'][f'map/{key}.xmp'],
        width=256, height=256, flags_b64=data['flags_b64'], metadata_b64=data['metadata_b64'],
        initial_list_observed=False, complete=False))
    npc = dict(key='5:6', kind=5, id=6, resource=rid, entry_generation=29, cell=cell)
    world['entities']['5:6'] = npc
    world.update(pets={}, pet_roster_revision=0,
                 owner_motion_eligibility=dict(epoch=state['epoch'],entry_generation=generation,
                     kind='entry',generation=1,confirmed=False,target=None,motion_revision=None))
    # The tile four cells west of Preda is blocked. Use a walkable approach
    # within the same NPC envelope, without modifying any collision bits.
    x,y = cell[0]-4, cell[1]+4
    assert b64decode(data['flags_b64'])[x*256+y] == 0, (key,x,y)
    world['player'].update(name='离线问路',cell=[x,y])
    for m in state['latest']:
        m['generation'] = 0
        m['cell'] = m['target'] = world['player']['cell']
    page.evaluate("""async s=>{
      const v=worldPreview,live=v.live;
      live.post=live.get=()=>{__offlineForbidden.push('API');throw Error('No transport')};
      Object.assign(s.world.map_collision,{profile:MapCollision.PROFILE,scope:MapCollision.SCOPE});
      await live.sync(s,live.generation);
      v.setPaused(true);v.render();
      window.reply=(text,route)=>{
        const npc=npcUI.world.entities['5:6'];
        const dialog={resource:npc.resource,npc:6,request_id:'clue',revision:4,text,
          speaker_generation:29,inquiry_route:route,text_encoding_valid:true,options:[]};
        npcUI.event({type:'npc_session',state:{dialog},result:{status:'received',request_id:'clue'}});
      };
    }""",state)
    front(page, 'npc-panel')


def verify(page,out,report,originals=()):
    page.set_default_timeout(3500)
    setup(page,'060',[75,58],259,1)
    page.evaluate("""()=>{
      window.choices=[];
      for(const id of ['daily-route-start','daily-route-preview','npc-open','npc-close'])
        document.getElementById(id).addEventListener('click',()=>choices.push(id));
    }""")
    source='*** 继续任务之前, 你需要到黑尔斯波入口去找奥丁(X：195，Y：76)'
    button=page.locator('#npc-route-hint button')
    for w,h in VIEWPORTS:
        page.set_viewport_size(dict(width=w,height=h))
        page.evaluate("""text=>{
          choices.length=0;
          document.getElementById('npc-routes').open=false;
          reply(text,'odin');
        }""",source)
        assert page.locator('#npc-text').inner_text()==source
        assert '奥丁（153，156）' in page.locator('#npc-route-hint').inner_text()
        assert page.locator('#npc-route-hint').evaluate('(e)=>e.scrollHeight<=e.clientHeight')
        assert page.locator('#npc-options button').count()==0
        button.hover()
        button.focus()
        assert page.evaluate("""()=>{
          const el=document.activeElement;
          npcUI.paint();
          return document.activeElement===el&&el===document.querySelector('#npc-route-hint button');
        }""")
        page.screenshot(path=out/f'{w}-reply.png')
        if w==1280:
            button.press('Enter')
        else:
            button.click()
        assert page.locator('#daily-destination').input_value()=='odin'
        assert button.is_hidden()
        assert page.locator('#npc-route-hint').evaluate("e=>getComputedStyle(e).color==='rgb(35, 79, 55)'")
        assert page.locator('#daily-route-next').inner_text().startswith('贝赫鲁 → 贝赫鲁南部')
        status=page.locator('#daily-route-status').inner_text()
        assert '已标出下一段可通行路线' in status, status
        assert page.evaluate('choices')==['daily-route-preview']
        assert page.locator('#npc-text').inner_text()==source
        page.locator('#daily-route-start').click(trial=True)
        page.screenshot(path=out/f'{w}-preview.png')
        report['checks'].append(f'{w}×{h} clue → preview only')
    page.evaluate("""text=>{
      document.getElementById('npc-routes').open=false;
      const select=document.getElementById('daily-destination');
      const old=document.querySelector('#npc-route-hint button');
      const entity=npcUI.world.entities['5:6'];
      choices.length=0;
      old.dispatchEvent(new MouseEvent('click',{detail:2}));
      select.disabled=true;old.click();select.disabled=false;
      npcUI.flow.pending={};old.click();npcUI.flow.pending=null;
      npcUI.flow.uncertain=true;old.click();npcUI.flow.uncertain=false;
      entity.entry_generation++;old.click();npcUI.paint();
      if(document.querySelector('#npc-route-hint button'))throw Error('stale speaker');
      entity.entry_generation--;reply(text,'odin');old.click();
      const current=document.querySelector('#npc-route-hint button');
      npcUI.flow.dialog.revision++;current.click();
      reply(text,'preda');
    }""",source)
    assert button.count()==0 and not page.evaluate('choices')
    report['checks'].append('repeat, busy route, pending, uncertain, replaced speaker, stale button, changed revision and wrong destination')
    for key,cell,rid,route,expected,seq in [
            ('015',[168,123],224,'shira','隋拉（75，58）',2),
            ('021',[191,194],314,'elder','村长老奶奶（45，39）',3),
            ('031',[96,191],266,'odin','奥丁（153，156）',4)]:
        setup(page,key,cell,rid,seq)
        page.evaluate("route=>{choices.length=0;reply('离线路标核验',route)}",route)
        assert expected in page.locator('#npc-route-hint').inner_text()
        button.click()
        assert page.locator('#daily-destination').input_value()==route
        assert page.evaluate('choices')==['daily-route-preview']
        status=page.locator('#daily-route-status').inner_text()
        assert '已标出下一段可通行路线' in status, (key,status)
        report['checks'].append(key+' offline preview to '+route)
    for seq,(rid,text,route) in enumerate(originals,5):
        from npc_policy import INQUIRIES
        (key,x,y) = INQUIRIES[rid][0]
        setup(page,key,[x,y],rid,seq)
        page.evaluate("([text,route])=>{choices.length=0;reply(text,route)}",[text,route])
        assert page.locator('#npc-text').text_content()==text
        assert page.locator('#npc-route-hint').evaluate('(e)=>e.scrollHeight<=e.clientHeight')
        button.click()
        assert page.locator('#daily-destination').input_value()==route
        assert page.evaluate('choices')==['daily-route-preview']
        status=page.locator('#daily-route-status').inner_text()
        assert '已标出下一段可通行路线' in status, (key,route,status)
        report['checks'].append(f'{key} original line, synthetic preview to {route}')
    report.update(synthetic=True, live=False, original_replies=len(originals))


if __name__=='__main__':
    parser=ArgumentParser()
    parser.add_argument('--output',required=True)
    parser.add_argument('--original',action='store_true',help='Also test the pinned local S0-D replies')
    args=parser.parse_args()
    originals=[]
    if args.original:
        sys.path.insert(0,str(ROOT/'tools'))
        from review_tree_directions import reviewed
        originals=reviewed()
    raise SystemExit(run_page(args.output,'tree-directions-',(__file__,SOURCE,
        'tests/browser/test_world_shell_offline.py','tests/browser/test_skills_browser.py',
        'tools/review_tree_directions.py','gateway/npc_policy.py','research/s0/d/scripts.tsv'),
        lambda page,out,report:verify(page,out,report,originals)))
