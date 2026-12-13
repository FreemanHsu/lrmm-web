"""Synthetic re-entry in real Chrome. No login, API access, real movement or item changes."""
import argparse
from experience_controls import SOURCE, front, close, direct_mode
from offline_page import run_page
from test_skills_browser import snapshot
from test_world_map_offline import SYNC


def verify(page, out, report):
    state=snapshot()
    state['world']['player']['name']='离线验证'
    state['entry_generation']=5
    state['latest'][0]['generation']=1
    page.set_viewport_size(dict(width=1280,height=720))
    page.evaluate(SYNC,state)
    page.evaluate("""async()=>{
      const live=worldPreview.live;
      window.__localCalls=[];
      live.post=async(path,body)=>{
        __localCalls.push(path);
        if(path!=='/api/resync'||body.epoch!==live.epoch)throw Error('unexpected local intent');
        return {resyncing:true,epoch:live.epoch};
      };
      window.__localEvent=fields=>live.event({...fields,id:live.lastId+1,epoch:live.epoch});
      window.__item={id:7,item:3704,count:2,kind:0,cell:live.motion.get(0).cell,generation:44};
      const m=live.motion.get(0);
      m.position_requires_resync=false;
      m.target=[m.cell[0]^1,m.cell[1]];
      battleHUD.paint();
    }""")
    sync=page.locator('#field-position')
    assert sync.is_hidden()
    for key in ['u','i']:
        page.keyboard.press(key)
        sync.wait_for(state='visible')
        page.keyboard.press('Escape')
        sync.wait_for(state='hidden')
    assert page.evaluate('__localCalls.length===0')
    report['checks'].append('gear and skill windows offer a manual position check without issuing a request')
    page.evaluate("""async()=>{
      const live=worldPreview.live;
      live.motion.get(0).position_requires_resync=true;
      await __localEvent({type:'drop',drop:__item});
    }""")
    assert page.locator('#direct-scene').is_checked()
    direct_mode(page,False)
    point = page.evaluate("""()=>{
      const p=WorldNavigation.gridToWorld(...__item.cell),canvas=document.getElementById('world');
      const c=gameplay.v.camera,rect=canvas.getBoundingClientRect();
      return {x:(p.x-c.x)*rect.width/canvas.width,y:(p.y-c.y)*rect.height/canvas.height};
    }""")
    page.locator('#world').dblclick(position=point)
    assert page.evaluate('__localCalls[0]==="/api/resync"')
    assert page.evaluate('__localCalls.length===1&&gameplay.selectedDrop===null')
    def recover():
        page.evaluate("""async()=>{
          for(const phase of ['reconnecting','reconnecting'])await __localEvent({type:'phase',phase});
          const live=worldPreview.live;
          await live.event({epoch:live.epoch+1,id:live.lastId+1,type:'phase',phase:'login'});
          for(const phase of ['characters','entering'])await __localEvent({type:'phase',phase});
        }""")
        state['epoch']+=1
        state['entry_generation']+=5
        state['last_event_id']=page.evaluate('worldPreview.live.lastId')
        page.evaluate(SYNC,state)
    recover()
    page.evaluate("document.getElementById('network-status').textContent='离线合成场景 · 未连接游戏服务器'")
    front(page,'command-panel')
    assert '等待地面同步' in page.locator('#drop-recovery').inner_text()
    assert '等待更新' in page.locator('#monster-list').inner_text()
    assert page.locator('#drop-reselect').is_hidden()
    page.screenshot(path=out/'waiting.png')
    page.evaluate("()=>__localEvent({type:'drop',drop:{...__item,generation:2}})")
    assert page.locator('#drop-pickup').is_disabled()
    assert page.evaluate('gameplay.selectedDrop===null')
    page.screenshot(path=out/'found.png')
    page.locator('#drop-reselect').click()
    assert page.evaluate("gameplay.selectedDrop==='7'&&gameplay.selectedDropSnapshot.generation===2")
    assert page.locator('#drop-pickup').is_enabled()
    assert '取消选择' in page.locator('#drop-cancel').inner_text()
    assert page.locator('#drop-reselect').is_hidden()
    assert page.evaluate('__localCalls.length===1&&worldPreview.liveWorld.inventory_operation===null')
    page.screenshot(path=out/'selected.png')
    report['checks']+=['double click routes to ordinary pickup', 'synthetic owner position resync only','late drop without automatic selection',
        'manual reselect takes fresh generation with no pickup or movement']
    close(page,'command-panel')
    direct_mode(page,True)
    # Another synthetic re-entry. This time the player stays on the field
    # and the ordinary pickup sender terminates in a local pending response.
    page.evaluate("""()=>{
      worldPreview.live.motion.get(0).position_requires_resync=true;
    }""")
    page.locator('#world').click(position=point)
    assert page.evaluate('__localCalls.length===2 && __localCalls[1]==="/api/resync"')
    recover()
    mirror=page.locator('#field-reselect')
    assert page.locator('#command-panel').is_hidden() and mirror.is_hidden()
    field=page.locator('#field-drop')
    assert field.is_visible() and '等待地面同步' in field.inner_text()
    assert page.locator('#field-position').is_hidden()
    page.evaluate("""async()=>{
      window.__pickupIntents=[];
      worldPreview.live.post=async(path,body)=>{
        __pickupIntents.push({path,body:structuredClone(body)});
        return {kind:'pickup_item',status:'pending',request_id:body.request_id,drop:body.expected};
      };
      await __localEvent({type:'drop',drop:{...__item,generation:3}});
    }""")
    mirror.wait_for(state='visible')
    assert mirror.inner_text()=='拾取当前掉落'
    assert field.inner_text()==page.locator('#drop-recovery').text_content()
    assert '×2' in field.inner_text() and '同位置' in field.inner_text()
    assert page.evaluate('__pickupIntents.length===0 && gameplay.selectedDrop===null')
    page.screenshot(path=out/'field-reselect.png')
    mirror.hover()
    page.mouse.down()
    page.evaluate("window.dispatchEvent(new Event('blur'))")
    page.mouse.up()
    assert page.evaluate('__pickupIntents.length===0 && gameplay.selectedDrop===null')
    mirror.click()
    assert page.evaluate("""__pickupIntents.length===1&&__pickupIntents[0].path==='/api/pickup'&&
        __pickupIntents[0].body.expected.generation===3&&__pickupIntents[0].body.epoch===worldPreview.live.epoch&&
        worldPreview.liveWorld.inventory_operation.status==='pending'""")
    assert mirror.is_hidden() and page.locator('#command-panel').is_hidden()
    page.locator('#world').click(position=point)
    assert page.evaluate('__pickupIntents.length===1')
    report['checks'].append('field-only direct button uses the new drop generation once, pending result blocks a repeated click')
    # Start a separate synthetic observation of the ordinary button boundary.
    page.evaluate(SYNC,state)
    page.evaluate("()=>__localEvent({type:'drop',drop:{...__item,generation:4}})")
    page.evaluate("""()=>{
      window.__ordinary=0;
      document.getElementById('drop-pickup').onclick=()=>__ordinary++;
    }""")
    canvas=page.locator('#world')
    canvas.click(position=point,modifiers=['Shift'])
    assert page.evaluate('__ordinary===0')
    canvas.click(position=point)
    assert page.evaluate('__ordinary===1')
    canvas.dblclick(position=point)
    assert page.evaluate('__ordinary===2')
    page.evaluate("()=>__localEvent({type:'drop',drop:{...__item,id:8,generation:3}})")
    canvas.click(position=point)
    assert page.evaluate('__ordinary===2&&__localCalls.length===2&&__pickupIntents.length===1')
    report['checks']+=['single-click mode, Shift select, duplicate suppression, overlapping drops select only']
    page.evaluate(SYNC,state)
    page.evaluate("""()=>{
      const live=worldPreview.live;
      live.post=async(path,body)=>{
        __localCalls.push(path);
        if(path!=='/api/resync'||body.epoch!==live.epoch)throw Error('unexpected position request');
        return {resyncing:true,epoch:live.epoch};
      };
      live.motion.get(0).position_requires_resync=true;
      battleHUD.paint();
      document.getElementById('status').textContent='收到服务器 宠物 3 移动确认 · 目标 (1,2) · 附加延迟 0 ms';
    }""")
    sync=page.locator('#field-position')
    sync.wait_for(state='visible')
    assert '宠物 3 移动确认' not in page.locator('#field-log').inner_text()
    assert page.evaluate('__localCalls.length===2')
    # A change of affected party members while pressed invalidates the click.
    sync.hover()
    page.mouse.down()
    page.evaluate("""()=>{
      const v=worldPreview;
      for(let slot=1;slot<=3;slot++){
        const key='0:'+(slot-1);
        v.liveWorld.pets[key]={...v.liveWorld.pets[key],generation:slot};
        v.live.motion.set(slot,{...v.live.motion.get(0),slot,generation:slot,position_valid:false});
      }
      battleHUD.paint();
    }""")
    assert sync.inner_text() == '主人、宠1、宠2、宠3位置待确认 · 重新入图'
    assert sync.inner_text() == page.locator('#battle-position').text_content()
    page.mouse.up()
    assert page.evaluate('__localCalls.length===2')
    page.screenshot(path=out/'party-position.png')
    sync.click()
    assert page.evaluate('__localCalls.length===3 && __localCalls[2]==="/api/resync"'), (
        page.evaluate('__localCalls'),page.locator('#battle-status').text_content())
    assert sync.is_hidden() and page.locator('#command-panel').is_hidden()
    report['checks'].append('changed party label cancels held press, fresh field click resyncs once')
    report['synthetic']=True


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True)
    args=parser.parse_args()
    raise SystemExit(run_page(args.output,'world-loop-drop-',[
        __file__,SOURCE,'tests/browser/test_skills_browser.py','tests/browser/test_world_map_offline.py'],verify))
