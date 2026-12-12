"""Synthetic re-entry in real Chrome. No login, API, movement or pickup."""
import argparse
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
      live.motion.get(0).position_requires_resync=true;
      await __localEvent({type:'drop',drop:__item});
    }""")
    point = page.evaluate("""()=>{
      const p=WorldNavigation.gridToWorld(...__item.cell),canvas=document.getElementById('world');
      const c=gameplay.v.camera,rect=canvas.getBoundingClientRect();
      return {x:(p.x-c.x)*rect.width/canvas.width,y:(p.y-c.y)*rect.height/canvas.height};
    }""")
    page.locator('#world').dblclick(position=point)
    assert page.evaluate('__localCalls[0]==="/api/resync"')
    assert page.evaluate('__localCalls.length===1&&gameplay.selectedDrop===null')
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
    page.evaluate("document.getElementById('network-status').textContent='离线合成场景 · 未连接游戏服务器'")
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
    # Observe the ordinary button boundary, never perform another pickup.
    page.evaluate("""()=>{
      window.__ordinary=0;
      document.getElementById('drop-pickup').onclick=()=>__ordinary++;
    }""")
    page.locator('#play-help summary').click()
    page.locator('#direct-scene').check()
    page.keyboard.press('Escape')
    canvas=page.locator('#world')
    canvas.click(position=point,modifiers=['Shift'])
    assert page.evaluate('__ordinary===0')
    canvas.click(position=point)
    assert page.evaluate('__ordinary===1')
    canvas.dblclick(position=point)
    assert page.evaluate('__ordinary===2')
    page.evaluate("()=>__localEvent({type:'drop',drop:{...__item,id:8,generation:3}})")
    canvas.click(position=point)
    assert page.evaluate('__ordinary===2&&__localCalls.length===1')
    report['checks']+=['single-click mode, Shift select, duplicate suppression, overlapping drops select only']
    report['synthetic']=True


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True)
    args=parser.parse_args()
    raise SystemExit(run_page(args.output,'world-loop-drop-',[
        __file__,'tests/browser/test_skills_browser.py','tests/browser/test_world_map_offline.py'],verify))
