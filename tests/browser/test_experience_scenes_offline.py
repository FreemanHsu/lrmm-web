"""Four-size visual checks. All game data is synthetic or historical, all network loads are local static files."""
from argparse import ArgumentParser
from experience_controls import front, close, SOURCE
from offline_page import run_page
from test_world_shell_offline import VIEWPORTS, seed
from test_native_entry_offline import lobby
from test_shop_sale_offline import SETUP as SHOP


def verify(page, out, report, recording=False):
    report.update(synthetic=True, player_time_seconds=0, scenes={}, limits=[
        'No game server, real map passage, movement, combat, skill, trade, logout or save proof.',
        'Screenshots and video use seeded states. Timings are not gameplay samples.'])
    page.set_default_timeout(4000)
    def scene(name, selector):
        assert name not in report['scenes']
        sizes = report['scenes'][name] = {}
        for width, height in (VIEWPORTS[:1] if recording else reversed(VIEWPORTS)):
            page.set_viewport_size(dict(width=width, height=height))
            page.evaluate('()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>r(true))))')
            node = page.locator(selector).first
            assert node.is_visible(), (name, selector)
            info = node.evaluate("""n=>{
              const r=n.getBoundingClientRect(),root=document.documentElement;
              return {width:r.width,height:r.height,left:r.left,top:r.top,
                inside:r.left>=-1&&r.top>=-1&&r.right<=innerWidth+1&&r.bottom<=innerHeight+1,
                fixed:root.scrollHeight<=innerHeight&&root.scrollWidth<=innerWidth&&!scrollY}
            }""")
            sizes[f'{width}x{height}'] = info
            assert info['inside'] and info['fixed'], (name,width,info)
        page.screenshot(path=out/(name+'.png'))
        if recording:
            page.wait_for_timeout(700)
        report['checks'].append(name)

    lobby(page)
    scene('login','#character-login')
    page.evaluate('showRoster(roster)')
    page.locator('#character-selection input[value="2"]').check()
    scene('selection','#character-selection')
    assert page.evaluate('attempts.length===0')
    page.evaluate("""()=>{
        selectUI.setState({epoch:3,phase:'offline'});createUI.setState({epoch:3,phase:'offline'});
    }""")
    page.evaluate(SHOP)
    page.evaluate("""async()=>{
      const s=__t382.state(382,true),w=s.world,l=worldPreview.live;
      s.entry_generation=w.map_collision.entry_generation;
      s.storage_capabilities={84:{map:'057',open:true,item_ids:[5904]}};
      w.entities['5:8']={key:'5:8',kind:5,id:8,resource:84,cell:[72,82],budget:0};
      s.storage_session={session_id:'fixture',generation:1,npc_key:'5:8',resource:84,closed:false,
        pending:null,uncertain:false,state:{complete:true,revision:1,catalog:{unowned:0,item_capacity:20,
        pet_capacity:20,pets:{},items:{3:{slot:3,item:5904,count:1}},stored_gold:0},item_details:{}}};
      w.synthesis_techniques_complete=true;w.synthesis_techniques=[1,4,16,0,0,0,0,0,0,0];
      await l.sync(s,l.generation);worldPreview.render();
    }""")
    scene('entry','#field-map-name')
    front(page,'shop-panel')
    scene('shop','#shop-panel')
    assert page.locator('#shop-sale-source').is_visible()
    front(page,'bag-panel')
    shop=page.locator('#shop-panel').bounding_box()
    bag=page.locator('#bag-panel').bounding_box()
    assert bag['x']+bag['width']<=shop['x'],(bag,shop)
    scene('goods-and-bag','#bag-panel')
    close(page,'bag-panel')
    close(page,'shop-panel')
    front(page,'storage-panel')
    close(page,'system-panel')
    assert page.locator('#storage-items button').count()
    scene('warehouse','#storage-panel')
    close(page,'storage-panel')
    page.locator('#world').focus()
    page.keyboard.press('Escape')
    page.keyboard.press('j')
    cells=page.locator('#technique-values td:nth-child(2)')
    assert cells.all_text_contents()==['1','4','16']+['0']*7
    assert page.locator('#system-panel').is_visible()
    scene('techniques','#technique-panel')
    page.keyboard.press('j')
    assert page.locator('#technique-outcome').is_visible()
    page.keyboard.press('j')
    assert page.locator('#technique-panel').is_hidden()
    close(page,'system-panel')
    assert page.evaluate('__t382.posts.length===0')
    page.evaluate("""()=>worldPreview.live.event({type:'phase',phase:'transitioning',epoch:383})""")
    assert page.evaluate('!worldPreview.live.ready')
    assert page.locator('main').get_attribute('data-game-phase')=='transitioning'
    scene('transition','#field-wait')
    seed(page)
    assert page.locator('#field-wait').is_hidden()
    assert page.locator('main').get_attribute('data-game-phase')=='ready'
    assert page.locator('.native-face:enabled').count()==4
    scene('party','.native-portraits')
    front(page,'command-panel')
    scene('three-active','#command-panel')
    for width,height in (*VIEWPORTS,(430,800),(320,640)):
        page.set_viewport_size(dict(width=width,height=height))
        page.evaluate('()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>r(true))))')
        layout=page.locator('#command-panel').evaluate("""panel=>{
          const grid=panel.querySelector('#command-body'),battle=panel.querySelector('#battle-panel');
          return {columns:getComputedStyle(grid).gridTemplateColumns.split(' ').length,
            width:battle.clientWidth, overflow:panel.scrollWidth-panel.clientWidth,
            cards:grid.querySelectorAll('.party-card:not([hidden])').length}
        }""")
        assert layout['cards']==4 and layout['overflow']<=1,(width,layout)
        assert layout['columns']==(1 if width<=620 else 2),(width,layout)
        assert layout['width']>=(220 if width<=620 else 310),(width,layout)
        for selector in ('#drop-list','#monster-list'):
            page.locator(selector).hover()
    page.set_viewport_size(dict(width=1440,height=900))
    close(page,'command-panel')
    page.locator('#world').focus()
    page.keyboard.press('j')
    page.evaluate("""async()=>{
      const l=worldPreview.live;
      await l.event({type:'synthesis_techniques',id:l.lastId+1,epoch:l.epoch,complete:false,values:null});
    }""")
    assert cells.all_text_contents()==['待同步']*10
    page.keyboard.press('Escape')
    for name, key in [('pets','t'),('bag','u'),('role','y'),('skills','i'),('quest','q')]:
        page.keyboard.press(key)
        scene(name,'#'+name+'-panel')
        page.keyboard.press('Escape')
    point=page.evaluate("""()=>{
      const v=worldPreview,l=v.live,m=l.motion.get(0);
      const cell=[m.cell[0]-3,m.cell[1]-2],npc={key:'5:11',resource:263,id:11,kind:5,cell,entry_generation:601};
      window.dialogCheck={post:l.post,calls:[],npc};
      l.post=async(path,body)=>{
        dialogCheck.calls.push([path,body.npc_key,body.expected_resource]);
        return {status:'pending'};
      };
      v.liveWorld.entities[npc.key]=npc;npcUI.capabilities={263:{open:true}};npcUI.paint();v.render();
      const p=WorldNavigation.gridToWorld(...cell);
      return {x:p.x-v.camera.x,y:p.y-v.camera.y-23};
    }""")
    # This is an invented NPC placement and capability, not a map registration.
    canvas=page.locator('#world')
    page.evaluate("""()=>{
      dialogCheck.supported=shopUI.supported;
      shopUI.supported=n=>n===dialogCheck.npc;
    }""")
    canvas.click(position=point)
    assert page.locator('#shop-panel').is_visible()
    assert page.evaluate('!dialogCheck.calls.length && shopUI.selected?.key==="5:11"')
    close(page,'shop-panel')
    page.evaluate('()=>{shopUI.supported=dialogCheck.supported}')
    report['checks'].append('merchant focus cancels the scene press without extra dialogue or request')
    canvas.click(position=point,modifiers=['Shift'])
    assert page.evaluate('!dialogCheck.calls.length && npcUI.selected==="5:11"')
    close(page,'npc-panel')
    page.evaluate('worldPreview.live.motion.get(0).position_requires_resync=true')
    canvas.click(position=point)
    assert page.evaluate('!dialogCheck.calls.length')
    close(page,'npc-panel')
    page.evaluate('worldPreview.live.motion.get(0).position_requires_resync=false')
    canvas.click(position=point)
    assert page.evaluate('dialogCheck.calls')==[['/api/npc/open','5:11',263]],page.evaluate('[npcUI.selected,npcUI.busy,document.querySelector("#npc-status").textContent]')
    page.evaluate("""()=>{
      npcUI.flow={dialog:{npc:1,resource:263,revision:2,request_id:'offline',text_encoding_valid:true,
        text:'离线对话示例@去飞天猪附近找一找。',options:[]}};npcUI.paint();
    }""")
    scene('npc','#npc-panel')
    page.evaluate("""()=>{
      worldPreview.live.post=dialogCheck.post;delete gameplay.world.entities['5:11'];
      npcUI.flow={};npcUI.paint();delete window.dialogCheck;
    }""")
    close(page,'npc-panel')
    page.locator('#world').focus()
    page.keyboard.press('Escape')
    scene('system','#system-panel')
    assert page.locator('#live-disconnect').is_visible()
    close(page,'system-panel')
    page.locator('#world').focus()
    scene('combat','#field-target')
    page.keyboard.press('F3')
    assert page.locator('#field-cast').is_visible(),page.evaluate('[fireballUI.gate(),quickbarIntegration.ui.note]')
    scene('skill-preview','#field-cast')
    page.locator('#field-cast-cancel').click()
    page.evaluate("""()=>{
      const v=worldPreview,l=v.live;
      window.moves=[];l.post=async(path,body)=>{
        if(path!=='/api/move')throw Error('Only synthetic ground motion allowed');
        moves.push(body);return {request_id:1,epoch:l.epoch};
      };
    }""")
    page.locator('#world').click(position={'x':512,'y':360})
    assert page.evaluate('moves.length===1'),page.locator('#status').text_content()
    page.evaluate("""async()=>{
      const v=worldPreview,l=v.live;
      for(const a of moves[0].actors){
        const m=l.motion.get(a.slot);
        await l.event({...m,type:'update',epoch:l.epoch,slot:a.slot,target:a.target,
          motion_revision:(m.motion_revision||0)+1,received_ms:performance.now(),deadline:l.serverNow(),budget:5});
      }
      v.advance(50);v.render();
    }""")
    assert page.evaluate("worldPreview.moveProgress()==='moving'")
    scene('moving','#world')
    assert page.evaluate('moves.length===1&&!__offlineForbidden.length')


if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True)
    parser.add_argument('--record',action='store_true')
    args=parser.parse_args()
    raise SystemExit(run_page(args.output,'t1801-scenes-',(__file__, SOURCE, 'tests/browser/test_world_shell_offline.py',
        'tests/browser/test_native_entry_offline.py','tests/browser/test_shop_sale_offline.py',
        'docs/evidence/t716-pet-heal-actual02/report.json'),lambda p,o,r:verify(p,o,r,args.record),record=args.record))
