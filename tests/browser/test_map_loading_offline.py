"""Offline synthetic map-loading comparison. No live game or account data."""
import argparse
import json
from offline_page import ROOT, run_page
from test_chase_frames_offline import entry, ROUTE, ENTER, SAMPLE

TOWNS = [('111',[135,117]),('057',[155,99])]


def verify(page,out,report):
    page.set_viewport_size(dict(width=1440,height=900))
    report.update(synthetic=True,real_accounts=0,player_time_seconds=0)
    page.evaluate("""()=>{
        const proto = MapCollision.Store.prototype, original = proto.snapshot;
        window.samples = [];
        proto.snapshot = function(s){
            const t=performance.now();
            const result=original.call(this,s);
            samples.push(performance.now()-t);
            return result;
        };
    }""")
    route = TOWNS+ROUTE
    for seq,(key,cell) in enumerate(route*4,1):
        # Repeat the five sets of positive vitals with fresh entry identities.
        step = (seq-1)%len(route)+1
        state = entry(step,key,cell)
        state['epoch'] += seq-step
        state['entry_generation'] = seq
        state['world']['map_collision'].update(epoch=state['epoch'],entry_generation=seq)
        result = page.evaluate(ENTER,state)
        result['collisionMs'], = page.evaluate('samples.splice(0)')
        report['checks'].append(result)
        assert result['ready'] and result['map']==key and result['collision']=='active'
        assert result['pets']==3 and result['mobs']==(7 if key=='050' else 0)
        assert result['revision']==state['world']['pet_roster_revision']
        for i in range(3):
            hp,mp,hmax,mmax = state['world']['pets'][f'0:{i}']['stats'][10:14]
            assert result['bars'][i]==[f'HP {hp} / {hmax}',f'MP {mp} / {mmax}']
        assert page.evaluate("""p=>{
            const v=worldPreview, l=v.live, c=l.collision.current;
            function same(a,s){
                const bytes=atob(s);
                return a.length===bytes.length && a.every((x,i)=>x===bytes.charCodeAt(i));
            }
            return l.pending.size===0 && c.projection.entry_generation===p.entry_generation &&
                   same(c.flags,p.flags_b64) && same(c.metadata,p.metadata_b64);
        }""",state['world']['map_collision'])

    # Simulate damaged static assets after the reference route. Never allow
    # half of a new map to replace the working navigation, metadata or actors.
    for field in ('metadata_b64','flags_b64'):
        result = page.evaluate("""async field=>{
            const v=worldPreview, old=v.data, nav=v.nav, sim=v.sim;
            const original=MAP_WORLDS['111'];
            let rejected=false;
            try{
                MAP_WORLDS['111']={...original,[field]:'AA=='};
                await v.switchMap('111');
            }catch(e){rejected=e.message.includes('地图通行状态')}
            finally{MAP_WORLDS['111']=original}
            return {rejected,unchanged:v.data===old&&v.nav===nav&&v.sim===sim};
        }""",field)
        report[field] = result
        assert result==dict(rejected=True,unchanged=True), (field,result)


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output',required=True)
    sources = (__file__, SAMPLE, 'tests/browser/test_chase_frames_offline.py',
               'web/world.json',*(f'web/maps/{k}/world.json' for k in ('111','052','050')))
    raise SystemExit(run_page(parser.parse_args().output,'map-load-',sources,verify))
