"""Read-only DOM evidence. Credit one account on a single continuous login."""
import json
import time

# No private state, client functions, game requests or simulated input. Read
# displayed controls only. A changed sibling, clock, idle patrol or cooldown
# never earns time. Browser and host wall intervals must agree.
OBSERVER=r"""()=>{
 let actions=0;
 document.addEventListener('click',e=>{if(e.isTrusted)actions++},true);
 const by=id=>document.getElementById(id);
 setInterval(()=>{
  const m=document.querySelector('main'),c=by('world'),b=by('battle-panel');
  const ready=m?.dataset.sync==='ready'&&m.dataset.phase==='online'&&c?.dataset.player&&!c.hidden&&b&&!b.hidden;
  const sample=ready?[c.dataset.player,c.dataset.map,c.dataset.cell,c.dataset.entry,
    b.dataset.version,b.dataset.target||'',actions,by('game-xp').textContent,c.dataset.peers,
    c.dataset.pets,by('skill-status')?.dataset.casting||'']:null;
  window.observeActivity({doc:performance.timeOrigin,at:performance.now(),sample});
 },900);
}"""

class Activity:
    def __init__(self,art):
        self.file=(art/'activity.jsonl').open('w',buffering=1)
        self.start=self.last=self.prev=self.b=None
        self.active=0
        self.identities=[]
        self.n=0
        self.pause=True
        self.high=0
        self.bad=False

    def listen(self,page,index):
        page.expose_function('observeActivity',lambda payload:self.receive(index,payload))
        page.add_init_script('('+OBSERVER+')()')

    def begin(self,ids):
        self.identities=ids
        self.start=time.monotonic()
        self.wall=time.time()
        self.pause=False

    def receive(self,index,payload):
        if self.start is None:return
        now=time.monotonic()
        current=payload['sample']
        if current and current[0]!=self.identities[index]:
            self.bad=True
        if index:
            self.b=now if current else None
            return
        pair=bool(self.b and 0<=now-self.b<2.3)
        row={'t':round(now-self.start,4),'wall':round(time.time(),3),'pair':pair,**payload}
        credit=0
        prior=self.prev
        if not self.pause and current and pair and prior and prior['sample'] and prior['pair'] and prior['doc']==row['doc']:
            old=prior['sample']
            gap=now-self.last
            browser=(row['at']-prior['at'])/1000
            changed=current[1:5]!=old[1:5] or current[6]!=old[6]
            if changed and 0<gap<=2 and 0<browser<=2:
                credit=min(gap,browser)
        self.active+=credit
        self.n+=1
        row.update(credit=round(credit,6),active=round(self.active,4))
        self.file.write(json.dumps(row,ensure_ascii=False,separators=(',',':'))+'\n')
        self.prev=row if not self.pause else None
        self.last=now
        if int(self.active//300)>self.high:
            self.high=int(self.active//300)
            print('ACTIVE',self.stats(),flush=True)

    def stats(self):
        wall=round(time.monotonic()-self.start,3)
        return dict(wall=wall,active=round(self.active,3),excluded=round(wall-self.active,3),samples=self.n)

    def end(self,art):
        self.pause=True
        self.file.flush()
        data=self.stats()
        data['start_epoch_seconds']=self.wall
        data['end_epoch_seconds']=time.time()
        assert not self.bad and self.active>=7200 and data['end_epoch_seconds']-self.wall>=7200
        (art/'duration.json').write_text(json.dumps(data,indent=2)+'\n')
        return data
