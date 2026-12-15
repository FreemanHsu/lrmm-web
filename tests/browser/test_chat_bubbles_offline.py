"""Synthetic local speech through the normal event adapter and stage in Chrome."""
from argparse import ArgumentParser
from test_social_scenes_offline import FIXTURE, SOURCES, ROOT, VIEWPORTS, seed, settle, run_page

INIT = """()=>{
 const v=worldPreview,l=v.live,w=v.liveWorld;
 // Simulate an already running gateway so even an expired timestamp is unsigned.
 l.offset=60000;
 const peer=Object.values(w.entities).find(e=>e.kind===3&&e.name==='East');
 let id=0;
 window.line=async ({channel='local',self=false,text='@c',delta=0,age=0,dup=false,
                      previous=false,wrong=false,history=false,noProof=false,stamp}={})=>{
  const epoch=l.epoch,entry_generation=l.entryGeneration-Number(previous);
  if(!dup)id++;
  const row={channel,epoch,id,text,direction:'incoming',status:'received',
   entity_id:self?w.player.entity_id:peer.id,sender:wrong?'Wrong':self?w.player.name:peer.name};
  const chat={...chatUI.chat,entry_generation,messages:[row]};
  const speaker=noProof?undefined:{message:id,generation:self?0:peer.entry_generation+delta};
  if(history)chatUI.sync({chat,epoch,world:w,entry_generation,ready:true,phase:'online'},l.generation);
  // The gateway converts monotonic nanoseconds to fractional milliseconds.
  else await l.event({id:l.lastId+1,epoch,type:'chat_state',bridge_ms:stamp??(Math.floor(l.bridgeNow())+.25-age),
   chat,speaker});
  v.render();
  return [...document.querySelectorAll('#chat-bubbles span')].map(el=>el.dataset.chatIcon);
 };
}"""


def verify(page, out, report):
    report.update(synthetic=True, player_time_seconds=0)
    seed(page)
    page.evaluate((ROOT/FIXTURE).read_text(), {'type':0})
    page.evaluate(INIT)
    bubbles = page.locator('#chat-bubbles span')
    for width, height in VIEWPORTS:
        page.set_viewport_size(dict(width=width,height=height))
        settle(page)
        def line(**kw):
            return page.evaluate('opts=>line(opts)', kw)
        for bad in [dict(channel='party'),dict(channel='whisper'),dict(text='@A'),
                    dict(previous=True),dict(delta=1),dict(noProof=True),
                    dict(wrong=True),dict(age=5001),dict(stamp=-1),dict(stamp="1"),
                    dict(age=-1000),dict(history=True),dict(dup=True)]:
            assert line(**bad)==[],bad
        assert line()==['2']
        assert line(dup=True)==['2']
        assert line(self=True,text='@n')==['2','13']
        settle(page)
        assert bubbles.count()==2
        for b in bubbles.all():
            assert b.is_visible()
            assert b.evaluate("""e=>{
              const r=e.getBoundingClientRect(),s=getComputedStyle(e,'::before');
              return r.width===58&&r.height===58&&s.backgroundImage.includes('chat-emotes/icons.png')
                &&r.x>0&&r.y>0&&r.right<innerWidth&&r.bottom<innerHeight
                &&getComputedStyle(e).pointerEvents==='none'&&!scrollY;
            }""")
        page.screenshot(path=out/f'{width}-pair.png')
        # Reproduce the two 057 players' offset and pan along all screen edges.
        edges = page.evaluate("""()=>{
          const v=worldPreview,c=document.querySelector('#world'),w=c.width,h=c.height;
          const e=Object.values(v.liveWorld.entities).find(e=>e.kind===3&&e.name==='East');
          const p=gameplay.pos(e.key),b=document.querySelector('#chat-bubbles [data-chat-icon="2"]');
          const results=[];
          for(const [x,y] of [[w/2-352,h/2-336],[1,1],[w-1,1],[2,h-1],[w-1,h-1],
                              [-1,h/2],[w,h/2],[w/2,-1],[w/2,h],[w/2,h/2]]){
           chatUI.paintBubbles(c,{player:{pos:p}},{x:p.x-x,y:p.y-y});
           const r=b.getBoundingClientRect();
           if(x<0||x>=w||y<0||y>=h)results.push(b.hidden);
           else results.push(!b.hidden&&r.left>=3&&r.top>=3&&r.right<=innerWidth-3&&r.bottom<=innerHeight-3
            &&(r.bottom<y-90||r.right<x-25||r.left>x+25));
          }
          v.render();return results;
        }""")
        assert all(edges), (width, edges)
        assert line(text='附近')==['13'], 'peer text'
        assert line(self=True,text='改句')==[], 'self text'
        assert line(age=4550)==['2'], 'short life'
        page.wait_for_function('()=>{worldPreview.render();return !document.querySelector("#chat-bubbles span")}',timeout=1700)
        assert line(dup=True)==[], 'replayed short life'
        assert line()==['2'], 'new message'
        page.evaluate("""()=>{
          const e=Object.values(worldPreview.liveWorld.entities).find(e=>e.kind===3&&e.name==='East');
          e.entry_generation++;worldPreview.render();e.entry_generation--;
        }""")
        assert bubbles.count()==0, 'generation changed'
        assert line(dup=True)==[], 'replayed after reuse'
        assert line(self=True)==['2'], 'owner'
        page.evaluate('socialFixture.reset()')
        assert bubbles.count()==0, 'session reset'
        assert page.evaluate('socialFixture.posts.length')==0, 'unexpected post'
        report['checks'].append(dict(width=width,height=height))


if __name__=='__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True)
    raise SystemExit(run_page(parser.parse_args().output,'chat-bubbles-',(*SOURCES,__file__),verify))
