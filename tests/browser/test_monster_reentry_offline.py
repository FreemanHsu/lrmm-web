"""Two synthetic views of the 7c-03 lifecycle. No server, accounts or captured messages."""
from argparse import ArgumentParser
from offline_page import run_page
from experience_controls import front,close
from test_chase_frames_offline import entry,ENTER,SAMPLE
from test_world_shell_offline import VIEWPORTS


# Keep the projected generations independent. One viewer loses sight for
# part of the second encounter. Only local actor 3 starts a fresh attack.
SETUP = """a=>{
 const v=worldPreview,l=v.live,w=v.liveWorld,g=gameplay,key='4:168';
 let id=l.lastId||0;
 const mine='3:'+w.player.entity_id,other='3:'+(w.player.entity_id===22?23:22);
 const emit=data=>l.event({...data,id:++id,epoch:l.epoch,entry_generation:l.entryGeneration,
                         received_ms:performance.now()});
 const monster=(generation,hp,max_hp=hp,resource=197)=>emit({type:'entity',entity:{
   key,kind:4,id:168,entry_generation:generation,motion_revision:0,cell:[198,151],
   level:11,direction:0,budget:2,status:hp?0:1,hp,max_hp,resource,received_ms:performance.now()}});
 const remove=()=>emit({type:'entity_removed',key});
 const request=generation=>emit({type:'attack_requested',actor:3,target:key,target_entry_generation:generation});
 const strike=(source,damage,binding)=>emit({type:'combat',source,target:key,flags:5,extra:0,
   damage,opcode:source===mine?123:124,...binding});
 const death=async (generation,max_hp)=>{
   await monster(generation,0,max_hp);
   await emit({type:'entity_state',key,status:1,cell:[198,151]});
 };
 const first=a?13:35,second=a?53:78;
 window.trial={
  async initial(){await monster(first,55)},
  async firstDeath(){
   if(!a)await request(first);
   await death(first,55);
   await strike(a?other:mine,62,{target_entry_generation:first,received_after_death:true});
  },
  async again(){await remove();await monster(a?46:78,52)},
  async gap(){if(a){await remove();await monster(second,52)}},
  async middle(){
   if(a){
    await request(second);
    await emit({type:'attack_stopped'});
    await request(second);
    await monster(second,8,52);
    await strike(mine,44,{target_entry_generation:second});
   }else await strike(other,44,{target_unresolved:true});
  },
  async secondDeath(){
   await death(second,52);
   await strike(a?mine:other,43,a?{target_entry_generation:second,received_after_death:true}:{target_unresolved:true});
  },
  async replace(){
   await remove();
   await monster(a?89:119,55,55,247);
   await request(second);
   // Distinct synthetic value so the log cannot pass by reusing the previous line.
   await strike(mine,17,{target_entry_generation:second,received_after_death:true});
  },
  async burst(){
   // Separate synthetic burst after the replay. Displace the first hit
   // from the floating numbers without retiring its attack animation.
   const next='4:169',pet=other.replace('3:','0:'),generation=a?89:119;
   await emit({type:'entity',entity:{...w.entities[key],key:next,id:169,
     entry_generation:generation+1,cell:[198,152]}});
   await strike(other,1,{target_entry_generation:generation});
   for(let i=0;i<30;i++)await strike(pet,1,{target:next,target_entry_generation:generation+1});
   if(g.hits.length!==30||g.hits.some(h=>h.target!==next)||!g.attacks.has(other))
    throw Error('missing burst');
   await remove();
   if(g.attacks.has(other)||!g.attacks.has(pet)||g.hits.length!==30)
    throw Error('wrong actor cleared');
   await emit({type:'entity_removed',key:next});
   return !g.hits.length&&!g.attacks.has(pet)&&!l.pending.size;
  },
  cleared(){return !g.selected&&!g.selectedIdentity&&!w.combat.target&&!g.activeIdentity&&
    !g.fighting.size&&!g.hits.some(h=>h.target===key||h.source===key)&&!l.pending.size},
  clean(){return !w.combat.target&&!g.fighting.size&&!g.hits.some(h=>h.target===key)&&
    !g.attacks.has(mine)&&!g.attacks.has(other)&&!l.pending.size}
 };
}"""


def verify(page,out,report):
    report.update(synthetic=True,real_accounts=0,player_time_seconds=0)
    page.set_default_timeout(4000)
    target = page.locator('#field-target')
    messages = page.locator('#field-log .damage')
    def select():
        front(page,'command-panel')
        page.locator('#battle-nearest').click()
        close(page,'command-panel')
        target.wait_for(state='visible')
    def show(name,hp):
        text = target.inner_text()
        assert name in text and f'HP {hp}' in text, text
    def last(text):
        assert text in messages.last.inner_text(), messages.last.inner_text()
    for i,(width,height) in enumerate(VIEWPORTS):
        page.set_viewport_size(dict(width=width,height=height))
        for j,seat in enumerate('AB'):
            state = entry(i+1,'023',[196,149])
            seq = 2*i+j+1
            state['epoch'] += seq-(i+1)
            state['entry_generation'] = seq
            state['world']['map_collision'].update(epoch=state['epoch'],entry_generation=seq)
            assert page.evaluate(ENTER,state)['ready']
            page.evaluate(SETUP,seat=='A')
            page.evaluate('trial.initial()')
            select()
            show('大头鹰','55/55')
            page.evaluate('trial.firstDeath()')
            last('死亡后收到')
            show('大头鹰','0/55')
            page.evaluate('trial.again()')
            assert target.is_hidden() and page.evaluate('trial.cleared()'), 'first removal'
            select()
            page.evaluate('trial.gap()')
            if seat=='A':
                assert target.is_hidden() and page.evaluate('trial.cleared()'), 'sight gap'
                select()
            show('大头鹰','52/52')
            page.evaluate('trial.middle()')
            show('大头鹰','8/52' if seat=='A' else '52/52')
            last('大头鹰' if seat=='A' else '未确认实例')
            page.screenshot(path=out/f'{width}-{seat}-middle.png')
            page.evaluate('trial.secondDeath()')
            show('大头鹰','0/52')
            last('死亡后收到' if seat=='A' else '未确认实例')
            page.evaluate('trial.replace()')
            assert target.is_hidden() and page.evaluate('trial.cleared()&&trial.clean()'), 'reused resource'
            last('未确认实例')
            last('-17')
            assert '绿幽灵' not in messages.last.inner_text() and '死亡后收到' not in messages.last.inner_text()
            assert page.evaluate('gameplay.log.at(-1).includes("未确认实例")')
            select()
            show('绿幽灵','55/55')
            assert page.evaluate('trial.clean()&&!scrollY')
            page.screenshot(path=out/f'{width}-{seat}-new.png')
            assert page.evaluate('trial.burst()') and target.is_hidden()
            report['checks'].append(dict(width=width,seat=seat,middle_hit_bound=seat=='A',burst=31))


if __name__=='__main__':
    parser=ArgumentParser()
    parser.add_argument('--output',required=True)
    inputs=(__file__,SAMPLE,'web/maps/023/world.json','tests/browser/test_chase_frames_offline.py',
            'tests/browser/test_world_shell_offline.py','tests/browser/experience_controls.py')
    raise SystemExit(run_page(parser.parse_args().output,'monster-return-',inputs,verify))
