"""Motion bursts on the ordinary shell. Synthetic receipts, no server operations."""
import argparse
from offline_page import run_page
from test_world_shell_offline import seed


def verify(page, out, report):
    page.set_viewport_size(dict(width=1440, height=900))
    seed(page)
    report['runs'] = []
    for phase in ('idle', 'chase', 'pending'):
        info = page.evaluate("""async phase=>{
          const v=worldPreview,l=v.live,g=gameplay;
          const n=240,original=l.onUpdate,base=l.motion.get(0);
          let applied=0,mutations=0;
          l.onUpdate=e=>{applied++;original(e)};
          const ob=new MutationObserver(rs=>{mutations+=rs.length});
          ob.observe(document.body,{subtree:true,attributes:true,childList:true,characterData:true});
          if(phase!=='idle'){g.fighting.add(3);g.world.combat.target='4:23'}
          if(phase==='pending'){g.busy=true;g.attackFlight={world:g.world,epoch:l.epoch,stream:l.generation,target:g.selected,
            cancelled:false,settled:false,mayHaveSent:true}}
          const start=performance.now();
          for(let i=1;i<=n;i++){
            const rev=(base.motion_revision||0)+i;
            await l.event({...base,type:'update',epoch:l.epoch,id:l.lastId+1,slot:0,
              received_ms:start+i,motion_revision:rev,position_valid:false,position_requires_resync:true});
            await l.event({type:'owner_motion_eligibility',epoch:l.epoch,id:l.lastId+1,
             state:{epoch:l.epoch,entry_generation:l.entryGeneration||1,generation:1,kind:'attack',
               confirmed:false,target:base.target,motion_revision:null}});
          }
          const elapsed=performance.now()-start, before=mutations;
          await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)));
          ob.disconnect();l.onUpdate=original;
          const proof=g.world.owner_motion_eligibility;
          const result={phase,n,applied,before,mutations,elapsed,latest:l.motion.get(0).motion_revision,
            revision:(base.motion_revision||0)+n,revoked:proof?.confirmed===false,
            pending:g.busy,flight:!!g.attackFlight};
          g.fighting.clear();g.world.combat.target=null;g.busy=false;g.attackFlight=null;
          return result;
        }""", phase)
        report['runs'].append(info)
        print(info, flush=True)
        assert info['applied'] == info['n'] and info['latest'] == info['revision'] and info['revoked']
        assert info['pending'] == info['flight'] == (phase == 'pending')
        assert info['before'] < 8 * info['n'], 'movement caused a panel rebuild per receipt'
    report['checks'].append('Every movement applied. Owner authorization revoked immediately. No API calls.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True)
    raise SystemExit(run_page(parser.parse_args().output, 'chase-',
                              ['tests/browser/test_chase_offline.py', 'tests/browser/test_world_shell_offline.py'], verify))
